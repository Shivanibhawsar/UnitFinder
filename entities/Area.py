import constants
from services import GeometryUtils, ModelUtils
from services.GeometryUtils import signed_area


class Area:
    def __init__(self, boundary, user_name):
        self.boundary = boundary
        self.similar_plans = []
        self.door_location = None
        self.enclosure = []
        self.user_name = user_name


    @property
    def SimilarPlans(self):
        return self.similar_plans

    @property
    def DoorLocation(self):
        return self.door_location

    @property
    def Enclosure(self):
        return self.enclosure

    def to_json(self):
        return {
            'boundary': self.boundary,
            'similar_plans': self.similar_plans,
            'door_location': self.door_location,
            'enclosure': self.enclosure,
            'user_name': self.user_name
        }

    @classmethod
    def from_json(cls, json_data):
        area = cls(json_data['boundary'], json_data['user_name'])
        area.similar_plans = json_data['similar_plans']
        area.door_location = json_data['door_location']
        area.enclosure = json_data['enclosure']
        area.user_name = json_data['user_name']
        return area


    def max_width(self):
        max_width = max(point[0] for point in self.boundary) - min(point[0] for point in self.boundary)
        return max_width

    def max_height(self):
        max_height = max(point[1] for point in self.boundary) - min(point[1] for point in self.boundary)
        return max_height


    def transform_coordinates(self):
        # Find the leftmost bottom point
        min_x = min(self.boundary, key=lambda x: x[0])[0]
        min_y = min(self.boundary, key=lambda x: x[1])[1]

        # Shift all points based on the leftmost bottom point
        transformed_corners = [(round(point[0] - min_x, 2), round(point[1] - min_y, 2)) for point in self.boundary]

        left_bottom = min(transformed_corners, key=lambda x: (x[1], x[0]))
        start_index = transformed_corners.index(left_bottom)
        transformed_corners = transformed_corners[start_index:] + transformed_corners[:start_index]

        return transformed_corners

    def boundary_points(self, rect):
        rect_x_min, rect_y_min, rect_x_max, rect_y_max = rect
        areaBoundaryPoints = []
        for point in self.boundary:
            x, y = point
            if rect_x_min <= x <= rect_x_max and rect_y_min <= y <= rect_y_max:
                areaBoundaryPoints.append((x, y))
        return areaBoundaryPoints

    def area_element_points(self, selected_data, area_element):
        points = None
        selected_range = selected_data['range']
        if area_element == constants.ENCLOSURE:
            selected_rect = (selected_range['x'][0], selected_range['y'][0], selected_range['x'][1], selected_range['y'][1])
            points = self.boundary_points(selected_rect)
            self.enclosure = points
            print ("ENCLOSURE")
            print(self.enclosure)

        if area_element == constants.DOOR:
            areaCenter = GeometryUtils.center(selected_range)
            door_points, edge_type = self.calculate_intersection(areaCenter)
            door_x, door_y = GeometryUtils.get_x_y(door_points, edge_type)
            points = [door_x, door_y]
            self.door_location = [door_points]
            print ("DOOR")
            print (self.door_location)

        return points

    def calculate_intersection(self, areaCenter):
        # Find the nearest edge of the polygon to the rectangle center
        nearest_edge = None
        min_distance = float('inf')
        edge_type = None
        for i in range(len(self.boundary)):
            x1, y1 = self.boundary[i]
            x2, y2 = self.boundary[(i + 1) % len(self.boundary)]
            # Calculate distance from rectangle center to edge
            distance = abs((y2 - y1) * areaCenter[0] - (x2 - x1) * areaCenter[1] + x2 * y1 - y2 * x1) / (
                        (y2 - y1) ** 2 + (x2 - x1) ** 2) ** 0.5
            if distance < min_distance:
                min_distance = distance
                nearest_edge = ((x1, y1), (x2, y2))

        # Find intersection point of nearest edge with rectangle
        x1, y1 = nearest_edge[0]
        x2, y2 = nearest_edge[1]
        if x1 == x2:  # Edge is vertical
            edge_type = 'VERTICAL'
            intersection_x = x1
            intersection_y = areaCenter[1]
        elif y1 == y2:  # Edge is horizontal
            edge_type = 'HORIZONTAL'
            intersection_x = areaCenter[0]
            intersection_y = y1
        else:
            edge_type = 'DIAGONAL'
            m = (y2 - y1) / (x2 - x1)
            intersection_x = (areaCenter[0] * m + areaCenter[1] - m * x1 + (1 / m) * y1) / (m + (1 / m))
            intersection_y = m * (intersection_x - x1) + y1

        return (intersection_x, intersection_y), edge_type


    def set_similar_plans(self):
        data = {}
        transformed_corners = self.boundary
        if signed_area(self.boundary) > 0:
            print('HI')
            reversed_corners = list(reversed(transformed_corners[1:]))
            reversed_corners.insert(0, transformed_corners[0])
            transformed_corners = reversed_corners
        data[constants.BOUNDARY] = transformed_corners
        data[constants.ENCLOSURE] = self.enclosure
        data[constants.DOOR] = self.door_location
        #data[constants.BOUNDARY] = [[0.0, 0.0], [25.29, 0.0], [25.29, 27.13], [1.08, 27.13], [1.08, 13.14], [0.0, 13.14], [0.0, 0.0]]
        #data[constants.ENCLOSURE] = [[25.29, 27.13], [1.08, 27.13]]
        #data[constants.DOOR] = [[11.969622807017544, 0]]
        print ("DATA DICTIONARY")
        print (data)
        data = ModelUtils.transform_data(data)
        similar_designs = ModelUtils.get_similar_plans(data)
        self.similar_plans = similar_designs[0].tolist()
        return similar_designs[0]




