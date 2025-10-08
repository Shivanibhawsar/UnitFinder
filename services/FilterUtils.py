import constants

from services.DataUtils import feet_inch_to_float


async def retrieve_filtered_similar_designs_with_image( project, state, city, type, br_number, bathroom_number, area, width, depth, rating, tag, data):

    filtered_plans = data
    if project:
        filtered_plans = filtered_plans[filtered_plans[constants.PROJECT] == project]

    if state:
        filtered_plans = filtered_plans[filtered_plans[constants.STATE] == state]

    if city:
        filtered_plans = filtered_plans[filtered_plans[constants.CITY] == city]

    if type:
        filtered_plans = filtered_plans[filtered_plans[constants.UNIT_TYPE] == type]

    if br_number:
        filtered_plans = filtered_plans[filtered_plans[constants.BR_NUMBER] == br_number]

    if bathroom_number:
        filtered_plans = filtered_plans[filtered_plans[constants.BATHROOM_NUMBER] == bathroom_number]

    if width:
        min_width, max_width = width
        filtered_plans['Width_ft'] = filtered_plans[constants.WIDTH].apply(feet_inch_to_float)
        #filtered_plans[constants.WIDTH] = filtered_plans[constants.WIDTH].astype(float)
        filtered_plans = filtered_plans[
            (filtered_plans['Width_ft'] >= min_width) & (filtered_plans['Width_ft'] <= max_width)]

    if depth:
        min_depth, max_depth = depth
        filtered_plans['Depth_ft'] = filtered_plans[constants.LENGTH].apply(feet_inch_to_float)
        #filtered_plans[constants.LENGTH] = filtered_plans[constants.LENGTH].astype(float)
        filtered_plans = filtered_plans[
            (filtered_plans['Depth_ft'] >= min_depth) & (filtered_plans['Depth_ft'] <= max_depth)]

    if area:
        print (area)
        min_area, max_area = area
        filtered_plans[constants.AREA] = filtered_plans[constants.AREA].astype(float)
        filtered_plans = filtered_plans[(filtered_plans[constants.AREA] >= min_area) & (filtered_plans[constants.AREA] <= max_area)]

    if rating:
        if rating == "0":
            filtered_plans = filtered_plans[
                (filtered_plans[constants.RATING] == 0) |
                (filtered_plans[constants.RATING].isna())
                ]
        else:
            filtered_plans = filtered_plans[filtered_plans[constants.RATING] >= float(rating)]

    if tag:
        filtered_plans = filtered_plans[filtered_plans[constants.TAGS].apply(lambda x: tag in x)]

    filtered_plans_list = filtered_plans[constants.PLAN_ID].values

    return filtered_plans_list






