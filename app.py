import asyncio
import json
import pathlib
import secrets
from datetime import timedelta, datetime
import dash
from dash import dcc, html
import plotly.graph_objs as go
from dash.dependencies import Input, Output, State
from dash.exceptions import PreventUpdate
import dash_bootstrap_components as dbc
from pydantic import ValidationError
from reportlab.lib.pagesizes import letter, A3
from reportlab.pdfgen import canvas
import io

import app_config
import constants
import flask
from flask import Flask, request, session, g, url_for, redirect

from controllers.DBConnection import connectDB
from controllers.RevitToolsDBController import *
from entities.Area import Area
import ui_layout
import pandas as pd
import dash_grocery

from controllers.ActivityDBController import *
from services import DataUtils, FilterUtils, UpdateUtils
from flask import send_file
import msal
from services.ChartUtils import barchart, piechart, barchart_userwise, save_charts, create_charts
from services.DataUtils import extract_elements, get_plan_data, add_plan_to_pdf, add_summary_page
from services.UpdateUtils import update_rating, update_tags

DEBUG = True
LOCAL = False
APP_PATH = str(pathlib.Path(__file__).parent.resolve())

server = Flask(__name__)
server.secret_key = secrets.token_hex(32)
server.config['SESSION_TYPE'] = 'filesystem'  # Use filesystem-based session
server.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=1)
app = dash.Dash(__name__, server=server)
app.title = "Unit Finder"

# --- MSAL Setup ---
def _build_msal_app(cache=None):
    return msal.ConfidentialClientApplication(
        app_config.CLIENT_ID,
        authority=app_config.AUTHORITY,
        client_credential=app_config.CLIENT_SECRET,
        token_cache=cache
    )

def _build_auth_url(scopes=None, state=None):
    return _build_msal_app().get_authorization_request_url(
        scopes or [],
        state=state or secrets.token_urlsafe(16),
        redirect_uri=url_for("authorized", _external=True)
    )


# --- Authentication Routes ---
@server.route("/login")
def login():
    auth_url = _build_auth_url(scopes=app_config.SCOPE)
    return redirect(auth_url)

@server.route(app_config.REDIRECT_PATH)
def authorized():
    cache = msal.SerializableTokenCache()
    if request.args.get('code'):
        result = _build_msal_app(cache=cache).acquire_token_by_authorization_code(
            request.args['code'],
            scopes=app_config.SCOPE,
            redirect_uri=url_for("authorized", _external=True)
        )
        if "error" in result:
            return f"Login error: {result.get('error_description')}", 400
        session["user"] = result.get("id_token_claims")
        session["token_cache"] = cache.serialize()
    return redirect("/")

@server.route("/logout")
def logout():
    session.clear()
    return redirect(
        f"{app_config.AUTHORITY}/oauth2/v2.0/logout?post_logout_redirect_uri="
        f"{url_for('login', _external=True)}"
    )

@app.callback(
    [Output('basic', 'figure'),
     Output('select-enclosure-btn', 'n_clicks'),
     Output('select-door-btn', 'n_clicks'),
     Output('reset-btn', 'n_clicks'),
     Output('basic', 'selectedData'),
     Output('enclosure-trace', 'data'),
     Output('door-trace', 'data'),
     Output('unit_coordinates_store', 'data'),
     Output('hidden-div', 'children')],
    [Input('select-enclosure-btn', 'n_clicks'),
     Input('select-door-btn', 'n_clicks'),
     Input('reset-btn', 'n_clicks'),
     Input('basic', 'selectedData'),
     Input('unit_coordinates_store', 'data')],
    [State('basic', 'figure'),
     State('select-enclosure-btn', 'n_clicks'),
     State('select-door-btn', 'n_clicks'),
     State('reset-btn', 'n_clicks'),
     State("enclosure-trace", "data"),
     State("door-trace", "data")]
)

def select_line(_, __, ___, selected_data, stored_area_json, existing_figure, n_enclosure_clicks, n_door_clicks, n_reset_clicks, enclosure_trace, door_trace):
    area_instance = Area.from_json(stored_area_json)
    area_corners = area_instance.boundary
    user_name = area_instance.user_name
    if (n_enclosure_clicks or n_door_clicks) and selected_data is None:
        existing_figure['layout'].update(dragmode='select')

        return existing_figure, n_enclosure_clicks, n_door_clicks, n_reset_clicks, selected_data, enclosure_trace, door_trace, area_instance.to_json(), json.dumps(area_instance.to_json())

    enclosure_flag = False
    door_flag = False



    if (selected_data is not None and 'range' in selected_data) or (selected_data is None and n_reset_clicks > 0):
        if n_reset_clicks > 0:
            n_enclosure_clicks = 0
            n_door_clicks = 0

        if n_enclosure_clicks > 0:
            print(constants.ENCLOSURE)
            enclosure_points = area_instance.area_element_points(selected_data, constants.ENCLOSURE)

            # Update color of intersection line to blue
            new_enclosure_trace = go.Scatter(
                x=[point[0] for point in enclosure_points],
                y=[point[1] for point in enclosure_points],
                mode='lines+markers',
                marker={'size': 10, 'color': 'blue'},
                line={'color': 'blue', 'width': 5},
                name='Enclosure',
                hoverinfo='none'
            )
            if enclosure_trace is None:
                enclosure_trace = new_enclosure_trace
            else:
                x_combined = enclosure_trace['x'] + list(new_enclosure_trace['x'])
                y_combined = enclosure_trace['y'] + list(new_enclosure_trace['y'])
                sub_combined_list = list(zip(x_combined, y_combined))
                sub_combined_list = sub_combined_list[1:]

                area_corners_tuples = [tuple(corner) for corner in area_corners]
                sublist_tuples = [tuple(corner) for corner in sub_combined_list]

                # Create the index dictionary
                index_dict = {value: index for index, value in enumerate(area_corners_tuples)}
                sorted_sublist_tuples = sorted(sublist_tuples, key=lambda x: index_dict[x])
                sorted_sublist = [list(corner) for corner in sorted_sublist_tuples]
                #index_dict = {value: index for index, value in enumerate(area_corners)}
                #sorted_sublist = sorted(sub_combined_list, key=lambda x: index_dict[x])
                x_coords, y_coords = zip(*sorted_sublist)
                x_combined = list(x_coords)
                y_combined = list(y_coords)
                area_instance.enclosure = sorted_sublist
                enclosure_trace = go.Scatter(
                    x=x_combined,
                    y=y_combined,
                    mode='lines+markers',
                    marker={'size': 10, 'color': 'blue'},
                    line={'color': 'blue', 'width': 5},
                    name='Enclosure',
                    hoverinfo='none'
                )
            n_enclosure_clicks = 0
            selected_data = None
            enclosure_flag = True

        if n_door_clicks > 0:
            print("Door selection")
            points = area_instance.area_element_points(selected_data, constants.DOOR)
            door_trace = go.Scatter(
                x=[point for point in points[0]],
                y=[point for point in points[1]],
                mode='lines+markers',
                marker={'size': 10, 'color': 'red'},
                line={'color': 'red', 'width': 5},
                name='Door',
                hoverinfo='none'
            )

            n_door_clicks = 0
            selected_data = None
            door_flag = True
        trace = []

        if n_enclosure_clicks == 0 and n_door_clicks == 0 and n_reset_clicks > 0:
            n_reset_clicks = 0
            door_trace = None
            enclosure_trace = None
            figure_data = [
                go.Scatter(
                    x=[point[0] for point in area_corners + [area_corners[0]]],
                    y=[point[1] for point in area_corners + [area_corners[0]]],
                    mode='lines+markers',
                    marker={'size': 10},
                    line={'color': 'black', 'width': 5},
                    name='Unit Boundary',
                    hoverinfo='none'
                )
            ]
        elif enclosure_trace != None and door_trace != None:
            print ("BOTH")
            trace.extend([enclosure_trace, door_trace])
            figure_data = [
                go.Scatter(
                    x=[point[0] for point in area_corners + [area_corners[0]]],
                    y=[point[1] for point in area_corners + [area_corners[0]]],
                    mode='lines+markers',
                    marker={'size': 10},
                    line={'color': 'black', 'width': 5},
                    name='Unit Boundary',
                    hoverinfo='none'
                ),
                enclosure_trace,
                door_trace
            ]
        elif enclosure_trace != None:
            figure_data = [
                go.Scatter(
                    x=[point[0] for point in area_corners + [area_corners[0]]],
                    y=[point[1] for point in area_corners + [area_corners[0]]],
                    mode='lines+markers',
                    marker={'size': 10},
                    line={'color': 'black', 'width': 5},
                    name='Unit Boundary',
                    hoverinfo='none'
                ),
                enclosure_trace
            ]
        else:
            figure_data = [
                go.Scatter(
                    x=[point[0] for point in area_corners + [area_corners[0]]],
                    y=[point[1] for point in area_corners + [area_corners[0]]],
                    mode='lines+markers',
                    marker={'size': 10},
                    line={'color': 'black', 'width': 5},
                    name='Unit Boundary',
                    hoverinfo='none'
                ),
                door_trace
            ]


        existing_figure['data'] = figure_data
        existing_figure['layout']['dragmode'] = 'select'
        return existing_figure, n_enclosure_clicks, n_door_clicks, n_reset_clicks, selected_data, enclosure_trace, door_trace, area_instance.to_json(), json.dumps(area_instance.to_json())

    else:
        return dash.no_update


@app.callback(
Output("alert-tag-added", "displayed"),
    Input("button-tag-plan", "n_clicks"),
    [State("dropdown-input-tag", "value"),
     State("current-index", "data"),
     State("image-index-store", "data")],
    prevent_initial_call=True,
)
def add_tag(n_clicks, tag_val, current_index, img_index):
    if n_clicks:
        if tag_val:
            collection = g.db[constants.DB_COLLECTION_PLAN]
            plan_id = img_index[current_index]
            update_tags(collection, plan_id, tag_val)
            return True
    raise PreventUpdate

@app.callback(
Output("alert-rating-added", "displayed"),
    Input("star-rating", "value"),
    [State("star-rating", "value"),
     State("current-index", "data"),
     State("image-index-store", "data")],
    prevent_initial_call=True,
)
def add_rating(ratingVal, _, current_index, img_index):
    if ratingVal:
            collection = g.db[constants.DB_COLLECTION_PLAN]
            plan_id = img_index[current_index]
            update_rating(collection, plan_id, ratingVal)
            return True
    raise PreventUpdate

@app.callback(
    [
     Output("current-index", "data", allow_duplicate=True,),
     Output("dropdown-input-tag", "value")
     ],
    [Input("prev-button", "n_clicks"),
     Input("next-button", "n_clicks"),],
    [
     State("current-index", "data"),
     State("image-list-store", "data"),
     State("current-batch-index", "data")
     ], prevent_initial_call=True,
)
def update_image_index(_, __, current_index, img_list, batch_index):
    ctx = dash.callback_context
    if not ctx.triggered:
        return dash.no_update

    trigger_id = ctx.triggered[0]["prop_id"].split(".")[0]

    batch_size = 10
    start = batch_index * batch_size
    end = min(start + batch_size, len(img_list))
    batch_plans = img_list[start:end]

    # Initialize current index within the batch
    if current_index is None or current_index < start or current_index >= end:
        current_index = start

    if trigger_id == 'prev-button':
        current_index -= 1
        if current_index < start:
            current_index = end - 1  # wrap around within batch
    elif trigger_id == 'next-button':
        current_index += 1
        if current_index >= end:
            current_index = start  # wrap around within batch
    elif trigger_id != 'star-rating':
        current_index = 0

    if current_index < 0:
        current_index = len(img_list) - 1
    elif img_list != None and current_index >= len(img_list):
        current_index = 0

    return current_index, ''


@app.callback(
    [Output("plan-container", "children"),
     Output("image-list-store", "data"),
     Output("image-index-store", "data"),
     Output("alert-no-similar-plans", "displayed"),
     Output("alert-no-enclosure", "displayed"),
     Output("alert-export-revit", "displayed"),
     Output("zip-hidden-div", "children"),
     Output("button-download", "n_clicks"),
     Output("current-index", "data"),
     Output("batch-navigation", "style"),
],
    [Input("button-run-operation", "n_clicks"),
     Input("current-index", "data"),
     Input("button-export-revit", "n_clicks"),
     Input("button-export-rhino", "n_clicks"),
     Input("button-download", "n_clicks")],
    [
        State('unit_coordinates_store', 'data'),
        State("current-index", "data"),
        State("image-list-store", "data"),
        State("image-index-store", "data"),
        State("dropdown-project", "value"),
        State("dropdown-state", "value"),
        State("dropdown-city", "value"),
        State("dropdown-type", "value"),
        State("dropdown-br-count", "value"),
        State("dropdown-bathroom-count", "value"),
        State("dropdown-rating", "value"),
        State("dropdown-tag", "value"),
        State('range-area-slider', 'value'),
        State('range-width-slider', 'value'),
        State('range-depth-slider', 'value'),
        State("alert-no-similar-plans", "displayed"),
        State("alert-no-enclosure", "displayed"),
        State("alert-export-revit", "displayed")
    ],
)
async def showSimilarPlans(run_clicks, current_index_change, export_revit_clicks, export_rhino_clicks, download_plan_clicks,
                     stored_area_json, current_index, plan_list, plan_index,
                     project, state, city, type, br_number, bathroom_number,
                     rating, tag, area, width, depth, __, ___, ____):

    ctx = dash.callback_context
    batch_style = {'display': 'flex'}
    export_revit_flag = False
    no_enclosure_flag = False
    similar_alert_open_flag = False
    similar_plans = []
    collection = g.db[constants.DB_COLLECTION_PLAN]
    plan_data = get_plan_data(collection)

    if not ctx.triggered:
        return dash.no_update


    trigger_id = ctx.triggered[0]["prop_id"].split(".")[0]
    print(trigger_id)
    filtered_plan_list = await FilterUtils.retrieve_filtered_similar_designs_with_image(project, state, city, type, br_number,
                                                                 bathroom_number, area, width, depth, rating, tag,
                                                                 plan_data)
    if plan_list is None:
        if stored_area_json:

            area_instance = Area.from_json(stored_area_json)
            user_name = area_instance.user_name
            logging.info(f"Received user data: {user_name}")
            update_runs(user_name)

            if len(area_instance.enclosure) == 0 or area_instance.door_location is None:
                no_enclosure_flag = True
                return [], plan_list, plan_index, similar_alert_open_flag, no_enclosure_flag, export_revit_flag, None, download_plan_clicks, current_index, batch_style

            similar_plans = area_instance.set_similar_plans()
            plan_index = DataUtils.get_common_plans(similar_plans, filtered_plan_list)
            plan_list = DataUtils.fetch_data_from_repository(plan_index)

        else:  # No area json, just filtering
            plan_index = filtered_plan_list
            plan_list = DataUtils.fetch_data_from_repository(filtered_plan_list)

    # Case 2: Re-run triggered by the "run-button"
    elif trigger_id == "current-index":
        pass
    elif trigger_id == "button-run-operation":
        current_index = 0
        if stored_area_json:
            area_instance = Area.from_json(stored_area_json)
            user_name = area_instance.user_name
            logging.info(f"Received user data: {user_name}")
            update_runs(user_name)

            if len(area_instance.enclosure) == 0 or area_instance.door_location is None:
                no_enclosure_flag = True
                batch_style = {'display': 'none'}
                return [], plan_list, plan_index, similar_alert_open_flag, no_enclosure_flag, export_revit_flag, None, download_plan_clicks, current_index, batch_style

            similar_plans = area_instance.set_similar_plans()
            plan_index = DataUtils.get_common_plans(similar_plans, filtered_plan_list)
            plan_list = DataUtils.fetch_data_from_repository(plan_index)

        else:  # No area json, just filtering
            plan_index = filtered_plan_list
            plan_list = DataUtils.fetch_data_from_repository(filtered_plan_list)


    # Determine the current image index
    if current_index is not None:
        current_index = int(current_index)
    else:
        current_index = 0

    if export_revit_clicks != None or export_rhino_clicks != None:
        plan_id = plan_index[current_index]
        app.layout['hidden-div'].children = [plan_id]
        #update_exports(user_name, plan_id)
        session.modified = True
        export_revit_flag = True

    if len(plan_list) <= 0:
        batch_style = {'display': 'none'}
        plan_index = similar_plans
        plan_list = DataUtils.fetch_data_from_repository(similar_plans)
        similar_alert_open_flag = True

    if len(plan_list) <= 0 and len(plan_index) <= 0:
        batch_style = {'display': 'none'}
        similar_alert_open_flag = True
        export_revit_flag = False
        return [], plan_list, plan_index, similar_alert_open_flag, no_enclosure_flag, export_revit_flag, None, download_plan_clicks, current_index, batch_style

    current_image = dcc.Loading(html.Div(
        [
            html.Div(
                className="image-wrapper",
                children=[
                    html.Div(
                        id="navigation-container",
                        style={
                            'position': 'relative',
                            'display': 'inline-block',

                        },
                        children=[
                            html.Div(
                                children=[
                                    html.Span('\u00AB', id="prev-button", ),
                                ]),

                            html.Div(
                                id='plan-image',
                                children=[html.Img(src=plan_list[current_index], className="d-block w-100",
                                                   style={
                                                       "width": "1920px",
                                                       "height": "1080px"
                                                   }
                                                   ), ]
                            ),
                            html.Div(

                                children=[
                                    html.Span('\u00BB', id="next-button", ),
                                ]),
                        ]),

                    html.Div(
                        id="plan-info-data",
                        style={'display': 'flex', 'align-items': 'center', 'margin-bottom': '-1em'},
                        children=[
                            html.Div(
                                id="plan-star-info",
                                style={'display': 'inline-block'},
                                children=[

                                    html.Div(id='plan-index', children=[
                                        html.H2([html.B(f'  {current_index + 1} / {len(plan_index)}')]),
                                    ]),
                                    html.Div(id='star', children=[
                                        dash_grocery.Stars(id='star-rating', count=5, size=50, edit=True), ]),
                                    html.P(style={'margin': '0px 0px'}, children=[html.B(f'DESIGNER REVIEWS')]),
                                    html.Div(style={'display': 'flex', 'align-items': 'center'}, id='star', children=[
                                        html.Div(style={'display': 'flex'}, children=[
                                            dash_grocery.Stars(id='star-rating-view', count=5, size=30, edit=False,
                                                               value=round(
                                                                   plan_data.iloc[int(plan_index[current_index]) - 1][
                                                                       constants.RATING] * 2) / 2)]), html.P(
                                            f'{round(plan_data.iloc[int(plan_index[current_index]) - 1][constants.RATING] * 2) / 2} out of 5',

                                            style={'display': 'flex', 'margin-left': '14px', 'font-size': '15px',
                                                   "margin-top": "22px", "padding": "0"})]),

                                    html.Div(id='userratings', children=[
                                        html.P(style={'color': 'black', 'font-size': '14px', 'font-weight': 600,
                                                      "margin": "0", "padding": "0"}, children=[
                                            f'{plan_data.iloc[int(plan_index[current_index]) - 1][constants.RATING_COUNT]} User Ratings'])]),
                                    html.P(style={'color': 'blue', 'font-size': '15px', "margin": "0", "padding": "0"},
                                           children=[
                                               f"Rate the plan if you haven't rated yet"]),

                                    html.Div(
                                        id="show-plan-data",
                                        children=[DataUtils.show_plan_data(int(plan_index[current_index]), plan_data)]
                                    ),
                                    html.Div(
                                        style={'display': 'flex', },
                                        children=[
                                            dbc.Input(
                                                type="text",
                                                id='dropdown-input-tag',
                                                placeholder="Add Tag",
                                                persistence=False,
                                                autocomplete="off",
                                                list='list-suggested-tags',

                                            ),
                                            html.Datalist(id='list-suggested-tags',
                                                          children=[html.Option(value='empty')]),
                                            html.Div(id='button-tag', children=[
                                                html.Button("Add Tags", id='button-tag-plan')]),

                                        ]
                                    ),

                                ]
                            ),

                        ]
                    ),

                ],
            ),

        ]
    ))
    if download_plan_clicks != None and download_plan_clicks > 0:
        plan_id = str(plan_index[current_index])
        batch_style = {'display': 'none'}
        download_plan_clicks = 0
        return current_image, plan_list, plan_index, similar_alert_open_flag, no_enclosure_flag, export_revit_flag, dcc.Location(
            id='download-link', href=f'/download/{plan_id}'), download_plan_clicks, current_index, batch_style


    return current_image, plan_list, plan_index, similar_alert_open_flag, no_enclosure_flag, export_revit_flag, None, download_plan_clicks, current_index, batch_style

@app.callback(
    [
        Output('dropdown-state', 'options'),
        Output('dropdown-city', 'options'),
        Output('dropdown-project', 'options'),
        Output('dropdown-br-count', 'options'),
        Output('dropdown-bathroom-count', 'options'),
        Output('list-suggested-tags', 'children'),
    ],
    [Input('dropdown-state', 'value')]
)
def load_all_dropdowns_and_tags(selected_state):
    collection = g.db[constants.DB_COLLECTION_PLAN]

    # ---- State Dropdown ----
    state_list = collection.distinct(constants.STATE)
    state_options = [{'label': s, 'value': s} for s in state_list if s]

    # ---- City Dropdown ----
    if selected_state:
        city_list = collection.distinct(constants.CITY, {constants.STATE: selected_state})
        city_options = [{'label': c, 'value': c} for c in city_list if c]
    else:
        city_options = []

    # ---- Project Dropdown ----
    project_list = collection.distinct(constants.PROJECT)
    sorted_project_list = sorted(project_list, key=DataUtils.custom_sort_key)
    project_options = [{'label': p, 'value': p} for p in sorted_project_list if p]

    # ---- Bedroom Count Dropdown ----
    br_list = collection.distinct(constants.BR_NUMBER)
    br_options = [{'label': str(b), 'value': b} for b in br_list if b is not None]

    # ---- Bathroom Count Dropdown ----
    bathroom_list = collection.distinct(constants.BATHROOM_NUMBER)
    bathroom_options = [{'label': str(b), 'value': b} for b in bathroom_list if b is not None]

    tag_options = [
        html.Option(value=tag, children=tag)
        for tag in collection.distinct(constants.TAGS)
    ]

    return state_options, city_options, project_options, br_options, bathroom_options, tag_options


@app.callback(
    [Output("dropdown-project", "value"),
     Output("dropdown-state", "value"),
     Output("dropdown-city", "value"),
     Output("dropdown-type", "value"),
     Output("dropdown-br-count", "value"),
     Output("dropdown-bathroom-count", "value"),
     Output("dropdown-rating", "value"),
     Output("image-list-store", "clear_data"),
     Output("image-index-store", "clear_data"),
     Output("current-index", "clear_data"),
     Output("range-area-slider", "value"),
    Output("range-width-slider", "value"),
    Output("range-depth-slider", "value"),
     Output("dropdown-tag", "value"),
     ],
    [Input("button-reset-filters", "n_clicks")],
)
def reset_dropdown_filters(n_clicks):
    area_slider_val = [600, 2000]
    width_slider_val = [20,60]
    depth_slider_val = [20,60]

    if n_clicks != None:
        img_list = True
        img_index = True
        current_index = True
    else:
        img_list = False
        img_index = False
        current_index = False

    return None, None, None, None, None, None, None, img_list, img_index, current_index, area_slider_val, width_slider_val, depth_slider_val, None


# Callback to log usage


@app.server.route('/download/<plan_id>')
def download_pdf(plan_id):
    zip_file_path = DataUtils.generate_plan_link(plan_id)
    # Serve the file as an attachment
    return send_file(zip_file_path, as_attachment=True)


async def wait_similar_plans():
    while True:
        stored_area_json = app.layout['hidden-div'].children
        if stored_area_json:
            similar_plans = stored_area_json
        else:
            similar_plans = []
        if len(similar_plans) > 0:
            return {
                'similar_plan': similar_plans
            }
        await asyncio.sleep(10)


@app.callback(Output('tutorial-link', 'href'),
              Input('button-tutorial', 'n_clicks'),
              prevent_initial_call=True)
def redirect_to_url(n_clicks):
    if n_clicks > 0:
        url = constants.TUTORIAL_LINK
        return url
    else:
        return dash.no_update

@app.server.before_request
def make_session_permanent():
    # Allow login and redirect route
    '''if request.path in ["/login", "/getAToken", "/favicon.ico"]:
        return
    # Check if user is authenticated
    if "user" not in session:
        return redirect("/login")'''
    flask.session.permanent = True
    g.db = connectDB()
    if 'user_id' not in session:
        session['similar_plans'] = None
        session.modified = True


@app.server.route('/unit-finder', methods=['POST'])
async def receive_data():
    print ("Welcome to Unit Finder Application :)!!")
    data = request.json
    area_corners = data['area_data']
    user_name = data['user_name']
    area_instance = Area(area_corners,user_name)
    transformed_area_corners = area_instance.transform_coordinates()
    app.layout = ui_layout.home_layout(transformed_area_corners, user_name)
    similar_plans = await wait_similar_plans()
    return {'status': 'success', 'received_data': data, 'unit_coordinates': transformed_area_corners, 'similar_plan': similar_plans}

@app.callback(Output('page-content', 'children'),
              [Input('url-2', 'pathname'),
               State('area_corners_store_revit', 'data')])
def display_page(pathname, stored_area_json):
    if pathname == '/home' or pathname == '/':
        return ui_layout.serve_layout(app, [], [])
    elif pathname == '/analytics':
        return ui_layout.analytics_layout()
    elif pathname == '/unit-finder':
        area_instance = Area.from_json(stored_area_json)
        transformed_area_corners = area_instance.boundary
        user_name = area_instance.user_name
        return ui_layout.serve_layout(app, transformed_area_corners, user_name)

def metric_analytics():
    dates, counts = ModelDBController().get_data()

    runs_over_time_plot = go.Figure(data=[
        go.Scatter(
            x=dates,
            y=counts,
            mode='lines+markers',
            line=dict(color='blue', width=4),
            marker=dict(symbol='circle', size=10),
            fill='tozeroy',
            fillcolor='rgba(0, 0, 255, 0.2)',
            hovertemplate='Number of Runs: %{y}',

        )
    ])

    runs_over_time_plot.update_layout(
        title='Number of Runs Over Time',
        xaxis_title='Date',
        yaxis_title='Number of Runs',
        height=600,
        xaxis=dict(tickformat='%Y-%m-%d')  # Format dates on x-axis
    )

    return runs_over_time_plot


@app.callback(
    Output('url-2', 'pathname'),
    Input('show-analytics-button', 'n_clicks'),
    prevent_initial_call=True
)
def show_analytics(n_clicks):
    if n_clicks:
        return '/analytics'
    else:
        return dash.no_update


@app.callback(
    Output('analytics-content', 'children'),
    Input('show-user-metrics', 'n_clicks')
)
def display_charts(n_clicks):
    if n_clicks == 0:
        return dash.no_update
    collection = g.db['unit-finder']
    # --- Fetch and process data ---
    all_users = list(collection.find({}, {"user_id": 1, "runs": 1, "_id": 0}))

    run_data = []
    for user in all_users:
        user_id = user["user_id"]
        for run in user.get("runs", []):
            run_data.append({
                "user_id": user_id,
                "timestamp": run["timestamp"]
            })

    if not run_data:
        return html.Div("No data available")

    df = pd.DataFrame(run_data)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['date'] = df['timestamp'].dt.date

    # --- Pie chart: Runs per user ---
    pie_df = df.groupby('user_id').size().reset_index(name='total_runs')
    pie_chart = piechart(pie_df)
    # --- Bar chart: Runs per date ---
    bar_df = df.groupby('date').size().reset_index(name='run_count')
    bar_chart = barchart(bar_df)
    total_runs = df.shape[0]  # total number of rows = total runs
    total_runs_div = html.Div(f"Total Runs: {total_runs}",
                              style={'fontSize': 20, 'fontWeight': 'bold', 'marginBottom': '20px'})
    save_charts(pie_chart, bar_chart)
    create_charts()
    return [
        total_runs_div,
        dcc.Graph(figure=pie_chart),
        dcc.Graph(figure=bar_chart),

    ]


@app.callback(
    Output("download-pdf-plans", "data"),
    Input("button-export-plans", "n_clicks"),
    State("image-list-store", "data"),
    State("image-index-store", "data"),
    State("dropdown-export", "value"),
    prevent_initial_call=True
)
def export_plans_to_pdf(n_clicks, plan_list, plan_index_list, top_plans):
    if not plan_list or not plan_index_list:
        return dash.no_update
    plan_collection = g.db[constants.DB_COLLECTION_PLAN]
    pdf_buffer = io.BytesIO()
    c = canvas.Canvas(pdf_buffer, pagesize=A3)

    # Combine images, IDs, and ratings
    rated_plans = []
    for b64_img, plan_id in zip(plan_list, plan_index_list):
        plan_data = plan_collection.find_one({"_id": str(plan_id)}) or {}
        rating = plan_data.get("rating", 0)
        rated_plans.append((b64_img, plan_id, rating))

    # Sort by rating descending
    rated_plans.sort(key=lambda x: x[2], reverse=True)

    if top_plans and top_plans != "ALL":
        try:
            top_n = int(top_plans)
            rated_plans = rated_plans[:top_n]
        except ValueError:
            pass  # if value is not convertible, just use all

    # Now unpack sorted lists
    sorted_plan_list = [x[0] for x in rated_plans]
    sorted_plan_index_list = [x[1] for x in rated_plans]

    # === Add summary page ===
    add_summary_page(c, sorted_plan_list, sorted_plan_index_list, plan_collection, columns=4)

    # === Add detail pages for each plan ===
    for b64_img, plan_id in zip(sorted_plan_list, sorted_plan_index_list):
        add_plan_to_pdf(c, b64_img, plan_id, plan_collection)

    c.save()
    pdf_buffer.seek(0)
    return dcc.send_bytes(pdf_buffer.getvalue(), "plans_with_info.pdf")

@app.callback(
    Output("batch-label", "children"),
    Output("current-batch-index", "data"),
    Output("image-list-store", "data", allow_duplicate=True),  # keep full plan list
    Output("image-index-store", "data", allow_duplicate=True), # keep full index list
    Output("current-index", "data", allow_duplicate=True),      # <-- NEW
    Input("batch-left", "n_clicks"),
    Input("batch-right", "n_clicks"),
    State("current-batch-index", "data"),
    State("image-list-store", "data"),      # all filtered plans
    State("image-index-store", "data"),     # all filtered plan indexes
    prevent_initial_call=True
)
def update_batch(left_clicks, right_clicks, batch_index, plan_list, plan_index_list):
    batch_size = 10
    ctx = dash.callback_context
    if not ctx.triggered:
        raise dash.exceptions.PreventUpdate

    button_id = ctx.triggered[0]["prop_id"].split(".")[0]

    if batch_index is None:
        batch_index = 0

    if button_id == "batch-left" and batch_index > 0:
        batch_index -= 1
    elif button_id == "batch-right":
        max_batch = (len(plan_list) - 1) // batch_size
        batch_index = min(batch_index + 1, max_batch)

    start = batch_index * batch_size
    end = min((batch_index + 1) * batch_size, len(plan_list))

    # Slice plans for this batch just for display
    batch_plans = plan_list[start:end]
    batch_indexes = plan_index_list[start:end]

    # Set current index to first plan of the selected batch
    current_index = start

    return f"{start+1}-{end}", batch_index, plan_list, plan_index_list, current_index


#Do we want to allow user to input a number to get Top rated plans(Like top 8 best plans after filtering) or we should get all plans visible in UI after fitering (which can be around 30 or more sometimes)?
@app.callback(Output('user-info', 'children'),
              Input('url-2', 'pathname'))
def display_user_info(_):
    from flask import session
    user_name = session.get('user', {}).get('name', 'Guest')
    return f"Welcome, {user_name}"

app.layout = html.Div([
    html.Div(id='user-info'),
    dcc.Location(id = 'url-2', refresh = False),
    html.Div(id = 'page-content'),
    dcc.Store(id='area_corners_store_revit'),
    html.Div(id='hidden-div', style={'display': 'none'}, children=[]),
    html.A("Logout", href="/logout"),
])

@app.server.route('/tool-usage', methods=['POST'])
def log_tool_usage():
    try:
        collection = g.db[constants.DB_COLLECTION_REVIT_TOOLS]
        data = request.json
        tool_name = data.get("tool")
        username = data.get("username")
        if not tool_name or not username:
            return {"status": "error", "message": "tool and username required"}, 400

        result = update_tool_runs(collection, tool_name, username)

        return result

    except ValidationError as e:
        return {"status": "error", "message": str(e)}, 400
    except Exception as e:
        return {"status": "error", "message": str(e)}, 500

# Running the server
if __name__ == "__main__":
    app.run(host="localhost", port=9000)



