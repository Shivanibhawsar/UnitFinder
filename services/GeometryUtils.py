import constants


def center(selected_range):
    x_center = (selected_range['x'][0] + selected_range['x'][1]) / 2
    y_center = (selected_range['y'][0] + selected_range['y'][1]) / 2
    return (x_center, y_center)


def get_x_y(points, edge_type):
    if edge_type == constants.HORIZONTAL:
        x = [points[0] - 2, points[0] + 2]
        y = [points[1], points[1]]
    else:
        x = [points[0], points[0]]
        y = [points[1] - 2, points[1] + 2]

    return x, y


# Function to calculate the signed area of the polygon
def signed_area(points):
    n = len(points)
    area = 0.0
    for i in range(n):
        x1, y1 = points[i][0], points[i][1]
        x2, y2 = points[(i + 1) % n][0], points[(i + 1) % n][1]
        area += (x2 - x1) * (y2 + y1)
    return area / 2.0