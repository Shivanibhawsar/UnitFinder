import pandas as pd
import ast
from functools import partial

import torch
from shapely.geometry import Polygon
import numpy as np
import cv2
from sklearn.metrics import euclidean_distances
from sklearn.neighbors import NearestNeighbors
import joblib
import math

from sklearn.preprocessing import MinMaxScaler


from controllers.PlanDBController import PlanDBController
from services.DataUtils import get_plan_data
from services.GeometryUtils import *

# Function to check the type of each element in a row
def check_row_type(row):
    return row.apply(type)

def convert_str_to_list(value):
        # Try evaluating the string as a literal
        evaluated_value = ast.literal_eval(value)
        # If the evaluated value is a tuple, convert it to a list of floats
        if isinstance(evaluated_value, tuple):
            return [float(coord) for coord in evaluated_value]
        # If it's not a tuple, return the value as is
        return evaluated_value

def polar_angle(origin, point):
    y_span = point[1] - origin[1]
    x_span = point[0] - origin[0]
    return math.atan2(y_span, x_span)

def transform_coordinates(area_corners):
    min_x = min(area_corners, key=lambda x: x[0])[0]
    min_y = min(area_corners, key=lambda x: x[1])[1]

    transformed_corners = [(round(point[0] - min_x,2), round(point[1] - min_y,2)) for point in area_corners]

    left_bottom = min(transformed_corners, key=lambda x: (x[1], x[0]))
    start_index = transformed_corners.index(left_bottom)
    transformed_corners = transformed_corners[start_index:] + transformed_corners[:start_index]
    if signed_area(transformed_corners) > 0:
        print ('HI')
        reversed_corners = list(reversed(transformed_corners[1:]))
        reversed_corners.insert(0, transformed_corners[0])
        transformed_corners = reversed_corners
    return transformed_corners


def transform_enclosure(enclosure_coordinates, area_corners):
    # Find the leftmost bottom point
    min_x = min(area_corners, key=lambda x: x[0])[0]
    min_y = min(area_corners, key=lambda x: x[1])[1]

    # Shift all points based on the leftmost bottom point
    transformed_enclosure = [(point[0] - min_x, point[1] - min_y) for point in enclosure_coordinates]

    return transformed_enclosure

def transform_door(door_coordinates, area_corners):
    # Find the leftmost bottom point
    min_x = min(area_corners, key=lambda x: x[0])[0]
    min_y = min(area_corners, key=lambda x: x[1])[1]

    # Shift all points based on the leftmost bottom point
    transformed_door = [(point[0] - min_x, point[1] - min_y) for point in door_coordinates]

    return transformed_door


def process_train_spatialdata():
    planDbController = PlanDBController(db_name='UnitFinder', collection_name='PlanRepository')
    plan_data = planDbController.get_data()
    data_spatial = plan_data[["outline", "enclosure", "door"]]

    area_corners_list = data_spatial['outline'].values.tolist()
    max_length = max(len(coords) for coords in area_corners_list)

    enclosure_list = data_spatial['enclosure'].values.tolist()
    max_length_enclosure = max(len(coords) for coords in enclosure_list)
    print ('MAX CORNER LENGTH:' + str(max_length))
    print('MAX ENCLOSURE LENGTH:' + str(max_length_enclosure))
    transform_and_pad_partial = partial(transform_and_pad, max_length=max_length)
    transform_and_pad_enclosure_partial = partial(transform_and_pad_enclosure, max_length=max_length_enclosure)
    data_spatial['enclosure'] = data_spatial.apply(
        lambda row: transform_enclosure(row['enclosure'], row['outline']), axis=1)
    data_spatial['door'] = data_spatial.apply(
        lambda row: transform_door(row['door'], row['outline']), axis=1)

    data_spatial['enclosure'] = data_spatial['enclosure'].apply(transform_and_pad_enclosure_partial)

    data_spatial['outline'] = data_spatial['outline'].apply(transform_and_pad_partial)

    data_spatial.to_csv('export_enclosure.csv')
    data_spatial.reset_index(inplace=True)

    features, labels = extract_features_vector(data_spatial)
    add_features = []
    for index, row in data_spatial.iterrows():
        outline = row["outline"]
        outline_u = outline[0]
        polygon = Polygon(outline_u)
        perimeter = polygon.length
        area = polygon.area
        f = [perimeter, area]
        add_features.append(f)


    non_spatial_features = np.array(add_features)
    non_spatial_features = np.array(non_spatial_features)

    features = np.array(features)
    labels = np.array(labels)
    print (features.shape)
    print (labels.shape)

    features_array_flattened = features.reshape(features.shape[0],  -1)
    print(features_array_flattened.shape)
    scaler = MinMaxScaler()
    combined_features = np.hstack((features_array_flattened, non_spatial_features))
    normalized_combined_features = scaler.fit_transform(combined_features)
    joblib.dump(scaler, 'feature_scaler.pkl')
    np.save('features.npy', normalized_combined_features)
    np.save('labels.npy', labels)

    trainVectorKNN(normalized_combined_features, labels)

    get_similar_plans(data_spatial)

# Extract image features using a pre-trained CNN
def extract_features(images):
    extracted_features = []
    for image in images:
        edges = cv2.Canny(image, 100, 200)  # Adjust the threshold values as needed
        features = np.ndarray.flatten(edges)
        extracted_features.append(features)
    extracted_features_array = np.array(extracted_features)
    print (extracted_features_array.shape)
    return extracted_features_array


# Build a similarity search index using K-nearest neighbor
def search_design_index(features):
    model = NearestNeighbors(metric='cosine')
    model.fit(features)
    joblib.dump(model, 'canny_kneighbour.pkl')
    return model

def trainVectorKNN(features, labels):
    model = NearestNeighbors(metric='manhattan')
    model.fit(features, labels)
    joblib.dump(model, 'vector_kneighbour_09232025.pkl')
    return model

def get_similar_plans(data):
    model = joblib.load('vector_kneighbour_09232025.pkl')
    query_feature, add_features = extract_features_vector_query(data)
    query_feature = np.array(query_feature)
    query_feature_array_flattened = query_feature.reshape(1, -1)

    non_spatial_features = np.array(add_features)

    normalized_features = np.array(non_spatial_features)
    scaler = joblib.load('feature_scaler.pkl')
    combined_features = np.hstack((query_feature_array_flattened, normalized_features))
    normalized_combined_features = scaler.transform(combined_features)
    _, similar_designs = model.kneighbors(normalized_combined_features, n_neighbors=10)
    print(similar_designs)
    similar_designs = similar_designs + 1
    print(similar_designs)
    print('Hello')

def extract_features_vector(data):
    features = []
    labels = []
    for index, row in data.iterrows():
        outline = row["outline"]
        label = row["index"]
        door_location = row["door"]
        enclosure = row["enclosure"]

        outline_weight = 1  # You can tune this
        enclosure_weight = 1
        door_weight = 1

        # Flatten the list of coordinates and concatenate with additional features
        corner_coordinates = [coord for point in outline for coord in point]
        enclosure_coordinates = [coord for point in enclosure for coord in point]
        #feature_vector = corner_coordinates + door_location + enclosure_coordinates
        feature_vector = (
                corner_coordinates * outline_weight +
                door_location * door_weight +
                enclosure_coordinates * enclosure_weight
        )
        # Append the feature vector to the features list
        features.append(feature_vector)
        labels.append(label)

    return features, labels

def extract_features_vector_query(data):
    outline_weight = 1
    enclosure_weight = 1
    door_weight = 1

    features = []
    add_features = []
    for index, row in data.iterrows():
        outline = row["outline"]
        enclosure = row["enclosure"]
        door_location = row["door"]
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


        if index == 792:
            features.append(feature_vector)
            add_features.append(f)
            break

    return features, add_features

def transform_and_pad(coords_list, max_length):
    transformed_coords = transform_coordinates(coords_list)
    padded_coords = [transformed_coords + [transformed_coords[0]] * (max_length - len(transformed_coords))]
    return padded_coords

def transform_and_pad_enclosure(transformed_coords, max_length):
    #transformed_coords = transform_enclosure(enclosure_list, area_corners)
    padded_coords = [transformed_coords + [transformed_coords[len(transformed_coords) - 1]] * (max_length - len(transformed_coords))]
    return padded_coords

def remove_duplicates_maintain_order(input_list):
    seen = set()
    unique_elements = []
    for element in input_list:
        if element not in seen:
            seen.add(element)
            unique_elements.append(element)
    return unique_elements

process_train_spatialdata()

