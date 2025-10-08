import numpy as np
import pandas as pd
from shapely.geometry import Polygon
from sklearn.preprocessing import MinMaxScaler
import joblib
from functools import partial
import tensorflow as tf
from tensorflow.keras import layers, Model, Input
from tensorflow.keras.optimizers import Adam

from configscripts.TrainData import transform_and_pad, transform_and_pad_enclosure, transform_enclosure, transform_door
from controllers.PlanDBController import PlanDBController


# Your existing transform and padding functions should be imported or defined here
# For brevity, assume they are same as your current transform_coordinates, transform_enclosure, transform_door, transform_and_pad, etc.

def extract_features_vector(data, outline_weight=6, enclosure_weight=1, door_weight=1):
    features = []
    labels = []
    for index, row in data.iterrows():
        outline = row["outline"]
        label = row["index"]
        door_location = row["door"]
        enclosure = row["enclosure"]

        corner_coordinates = [coord for point in outline for coord in point]
        enclosure_coordinates = [coord for point in enclosure for coord in point]

        feature_vector = (
            corner_coordinates * outline_weight +
            door_location * door_weight +
            enclosure_coordinates * enclosure_weight
        )
        features.append(feature_vector)
        labels.append(label)
    return np.array(features), np.array(labels)

class SiameseDataGenerator:
    def __init__(self, features, labels, batch_size=32):
        self.features = features
        self.labels = labels
        self.batch_size = batch_size
        self.label_to_indices = {label: np.where(labels == label)[0] for label in np.unique(labels)}

    def generate(self):
        while True:
            pairs_1 = []
            pairs_2 = []
            labels = []
            for _ in range(self.batch_size):
                idx = np.random.randint(0, len(self.features))
                x1 = self.features[idx]
                label = self.labels[idx]

                # Positive pair (same label, different index if possible)
                pos_idx = idx
                if len(self.label_to_indices[label]) > 1:
                    while pos_idx == idx:
                        pos_idx = np.random.choice(self.label_to_indices[label])
                else:
                    pos_idx = idx  # fallback, same example

                x2_pos = self.features[pos_idx]

                # Negative pair (different label)
                neg_label = label
                while neg_label == label:
                    neg_label = np.random.choice(list(self.label_to_indices.keys()))
                neg_idx = np.random.choice(self.label_to_indices[neg_label])
                x2_neg = self.features[neg_idx]

                pairs_1.append(x1)
                pairs_2.append(x2_pos)
                labels.append(1)  # positive = 1

                pairs_1.append(x1)
                pairs_2.append(x2_neg)
                labels.append(0)  # negative = 0

            yield [np.array(pairs_1), np.array(pairs_2)], np.array(labels)

def create_siamese_model(input_shape):
    def embedding_network(input_shape):
        inp = Input(shape=input_shape)
        x = layers.Dense(256, activation='relu')(inp)
        x = layers.Dropout(0.3)(x)
        x = layers.Dense(128, activation='relu')(x)
        x = layers.Dense(64, activation=None)(x)  # final embedding layer, no activation
        return Model(inp, x, name='embedding')

    embedding_net = embedding_network(input_shape)

    input_a = Input(shape=input_shape)
    input_b = Input(shape=input_shape)

    embedding_a = embedding_net(input_a)
    embedding_b = embedding_net(input_b)

    # L1 distance between embeddings
    l1_distance = layers.Lambda(lambda tensors: tf.abs(tensors[0] - tensors[1]))([embedding_a, embedding_b])

    output = layers.Dense(1, activation='sigmoid')(l1_distance)

    model = Model(inputs=[input_a, input_b], outputs=output)
    model.compile(loss='binary_crossentropy', optimizer=Adam(0.001), metrics=['accuracy'])

    return model, embedding_net

def process_train_spatialdata():
    # 1. Load your data from DB and preprocess as before
    planDbController = PlanDBController(db_name='UnitFinder', collection_name='PlanRepository')
    plan_data = planDbController.get_data()
    data_spatial = plan_data[["outline", "enclosure", "door"]]
    data_spatial.reset_index(inplace=True)

    # Apply your transform and padding functions here to 'outline', 'enclosure', 'door'
    max_length_outline = max(len(coords) for coords in data_spatial['outline'])
    max_length_enclosure = max(len(coords) for coords in data_spatial['enclosure'])

    transform_and_pad_partial = partial(transform_and_pad, max_length=max_length_outline)
    transform_and_pad_enclosure_partial = partial(transform_and_pad_enclosure, max_length=max_length_enclosure)

    data_spatial['enclosure'] = data_spatial.apply(lambda row: transform_enclosure(row['enclosure'], row['outline']), axis=1)
    data_spatial['door'] = data_spatial.apply(lambda row: transform_door(row['door'], row['outline']), axis=1)

    data_spatial['enclosure'] = data_spatial['enclosure'].apply(transform_and_pad_enclosure_partial)
    data_spatial['outline'] = data_spatial['outline'].apply(transform_and_pad_partial)

    # 2. Extract features and labels
    features, labels = extract_features_vector(data_spatial)

    # 3. Normalize features
    scaler = MinMaxScaler()
    features = scaler.fit_transform(features)
    joblib.dump(scaler, 'feature_scaler.pkl')

    # 4. Create data generator for training
    batch_size = 32
    generator = SiameseDataGenerator(features, labels, batch_size=batch_size)

    # 5. Create model
    input_shape = (features.shape[1],)
    model, embedding_net = create_siamese_model(input_shape)

    # 6. Train model
    steps_per_epoch = len(features) // batch_size
    model.fit(generator.generate(), steps_per_epoch=steps_per_epoch, epochs=20)

    # 7. Save models
    model.save('siamese_model.h5')
    embedding_net.save('embedding_model.h5')

    print("Training complete and models saved.")

def get_similar_plans_siamese(query_feature, embedding_model_path='embedding_model.h5', top_k=5):
    # Load scaler and embedding model
    scaler = joblib.load('feature_scaler.pkl')
    embedding_model = tf.keras.models.load_model(embedding_model_path, compile=False)

    # Load all features and labels from your database (or cache)
    planDbController = PlanDBController(db_name='UnitFinder', collection_name='PlanRepository')
    plan_data = planDbController.get_data()
    data_spatial = plan_data[["outline", "enclosure", "door"]]
    data_spatial.reset_index(inplace=True)

    # Transform and pad like during training
    max_length_outline = max(len(coords) for coords in data_spatial['outline'])
    max_length_enclosure = max(len(coords) for coords in data_spatial['enclosure'])

    transform_and_pad_partial = partial(transform_and_pad, max_length=max_length_outline)
    transform_and_pad_enclosure_partial = partial(transform_and_pad_enclosure, max_length=max_length_enclosure)

    data_spatial['enclosure'] = data_spatial.apply(lambda row: transform_enclosure(row['enclosure'], row['outline']), axis=1)
    data_spatial['door'] = data_spatial.apply(lambda row: transform_door(row['door'], row['outline']), axis=1)

    data_spatial['enclosure'] = data_spatial['enclosure'].apply(transform_and_pad_enclosure_partial)
    data_spatial['outline'] = data_spatial['outline'].apply(transform_and_pad_partial)

    features, labels = extract_features_vector(data_spatial)
    features = scaler.transform(features)

    # Compute embeddings for all floor plans
    embeddings = embedding_model.predict(features)

    # Compute embedding for query feature
    query_feature_scaled = scaler.transform(np.array([query_feature]))
    query_embedding = embedding_model.predict(query_feature_scaled)

    # Compute cosine similarity
    similarity = np.dot(embeddings, query_embedding.T).flatten()
    top_k_indices = similarity.argsort()[-top_k:][::-1]

    similar_plans = labels[top_k_indices]
    print(f"Top {top_k} similar plans: {similar_plans}")
    return similar_plans

if __name__ == "__main__":
    process_train_spatialdata()
