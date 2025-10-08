import numpy as np
import joblib
from shapely.geometry import Polygon
import constants


def get_similar_plans(data):
    model = joblib.load('resources//vector_kneighbour.pkl')
    query_feature, add_features = extract_features_vector_query(data)
    query_feature = np.array(query_feature)
    query_feature_array_flattened = query_feature.reshape(1, -1)

    non_spatial_features = np.array(add_features)
    normalized_features = np.array(non_spatial_features)

    #combined_features = np.hstack((query_feature_array_flattened, normalized_features))
    scaler = joblib.load('resources//feature_scaler.pkl')
    combined_features = np.hstack((query_feature_array_flattened, non_spatial_features))
    normalized_combined_features = scaler.transform(combined_features)
    _, similar_designs = model.kneighbors(normalized_combined_features, n_neighbors=20)
    print(similar_designs)
    similar_designs = similar_designs + 1
    print(similar_designs)
    return similar_designs


def extract_features_vector_query(data):
    outline_weight = 6
    enclosure_weight = 1
    door_weight = 1

    features = []
    add_features = []

    outline = data[constants.BOUNDARY]
    enclosure = data[constants.ENCLOSURE]
    door_location = data[constants.DOOR]
    corner_coordinates = [coord for point in outline for coord in point]
    enclosure_coordinates = [coord for point in enclosure for coord in point]
    #feature_vector = corner_coordinates + door_location + enclosure_coordinates
    feature_vector = (
            corner_coordinates * outline_weight +
            door_location * door_weight +
            enclosure_coordinates * enclosure_weight
    )
    outline_u = outline[0]
    polygon = Polygon(outline_u)
    perimeter = polygon.length
    area = polygon.area
    f = [perimeter, area]
    features.append(feature_vector)
    add_features.append(f)

    return features, add_features

def transform_data(data):
        enclosure = data[constants.ENCLOSURE]
        boundary = data[constants.BOUNDARY]
        max_length = 63
        max_length_enclosure = 55
        padded_boundary = [boundary + [boundary[0]] * (max_length - len(boundary))]
        print ("PADDED")
        print (padded_boundary)
        padded_enclosure = [enclosure + [enclosure[len(enclosure) - 1]] * (max_length_enclosure - len(enclosure))]
        data[constants.BOUNDARY] = padded_boundary
        data[constants.ENCLOSURE] = padded_enclosure

        return data