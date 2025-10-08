import uuid
from dash import dcc,html, Input, Output
import plotly.graph_objs as go
import dash_reusable_components as drc
import dash_bootstrap_components as dbc
from entities.Area import Area

def home_layout(area_corners, user_name):
    area_instance = Area(area_corners, user_name)
    area_instance_json = area_instance.to_json()
    return html.Div([
        #dcc.Location(id='url-2', refresh=False),
        #html.Div(id='page-content'),
        dcc.Store(id='area_corners_store_revit', data=area_instance_json),
        html.Div(id='hidden-div', style={'display': 'none'}, children=[]),
    ])

def serve_layout(app, area_corners, user_name):
    # Generates a session ID
    session_id = str(uuid.uuid4())

    if len(area_corners) > 0:
        area_instance = Area(area_corners,user_name)
        area_instance_json = area_instance.to_json()

        graph_div = dcc.Graph(
                                id='basic',
                                config={'staticPlot': False},
                                figure={
                                    'data': [
                                        go.Scatter(
                                            x=[point[0] for point in area_corners + [area_corners[0]]],
                                            y=[point[1] for point in area_corners + [area_corners[0]]],
                                            mode='lines+markers',
                                            marker={'size': 10},
                                            line={'color': 'black', 'width': 5},
                                            name='Unit Boundary',
                                            hoverinfo='none'
                                        )
                                    ],
                                    'layout': {
                                        'xaxis': {'range': [-10, area_instance.max_width( ) +10], 'visible': True, 'autorange': False
                                                  },
                                        'yaxis': {'range': [-10, area_instance.max_height( ) +10], 'visible': True, 'autorange': False ,},
                                        'height': 800,
                                        'width': 800,
                                        'clickmode': 'event+select'
                                    },
                                },
                            )
        button_div = html.Div(
                                id="button-select-group",
                                children=[
                                    html.Button('Select Enclosure', id='select-enclosure-btn', n_clicks=0),
                                    html.Button('Select Door', id='select-door-btn', n_clicks=0),
                                    html.Button('Reset', id='reset-btn', n_clicks=0),

                                ],
                            )
    else:
        graph_div = dcc.Graph(
            id='basic',
            config={'staticPlot': False},
            figure={
                'data': [],
                'layout': {
                    'xaxis': {'visible': False},
                    'yaxis': {'visible': False},
                    'height': 800,
                    'width': 800,
                    'clickmode': 'event+select'
                },
            },
        )
        button_div = html.Div()
        area_instance_json = []
        user_name = ""


    # App Layout
    return html.Div(
        id="root",
        children=[
            dcc.Store(id="area_corners_store", data=area_instance_json),
            dcc.Store(id="user_name_store", data=user_name),
            html.Div(session_id, id="session-id"),
            html.Div(
                id="app-container",
                children=[
                    # Banner display
                    html.Div(
                        id="title_logo",
                        children=[
                            html.Img(
                                id="ha_logo", src=app.get_asset_url("HA LOGO.jpg"),
                                width="700", height="150"
                            )
                        ],
                    ),

                    html.Div(
                        id="batch-navigation",
                        children=[
                            html.Button("←", id="batch-left", n_clicks=0, className="arrow-btn"),
                            html.Span(id="batch-label", children="1-10", style={'font-weight': 'bold'}),
                            html.Button("→", id="batch-right", n_clicks=0, className="arrow-btn"),
                            dcc.Store(id="current-batch-index", data=0)  # stores which batch user is on
                        ]
                    ),
                    dcc.Loading(html.Div(
                        id='plan-container',
                        children=[
                            graph_div,
                            button_div,

                        ],

                    )),
                    dcc.Loading(dcc.Download(id="download-pdf-plans")),

                    dcc.Store(id='enclosure-trace', storage_type="memory"),
                    dcc.Store(id='door-trace', storage_type="memory"),
                    dcc.Store(id='current-index', storage_type="memory"),  # Current Index of the Plan
                    dcc.Store(id="image-list-store", storage_type="memory"),  # Store predicted Image List
                    dcc.Store(id="image-index-store", storage_type="memory"),  # Store index of predicted Image list
                    html.Div(id='zip-hidden-div', style={'display': 'none'}), #Store PDF file temporary path
                    dcc.Store(id='unit_coordinates_store', data=area_instance_json),
                    dcc.Store(id="current-batch-index", data=0)  # stores which batch user is on

                ],

            ),
            html.Div(
                id="sidebar",
                children=[
                    html.Div(
                        id="banner",
                        children=[
                            html.Img(
                                id="logo", src=app.get_asset_url("logo.png")
                            ),
                            html.H2("Unit Finder v2", id="title"),
                        ],
                    ),

                    drc.Card(

                        [
                            html.Div(className="filter-row", children=[
                                html.Div(className="filter-label", children=[html.H4("Project")]),
                                html.Div(className="filter-dropdown", children=[
                                    drc.CustomDropdown(
                                        id="dropdown-project",
                                        options=[],
                                        searchable=False,
                                        placeholder="All..."
                                    ),
                                ]),
                            ]),

                            html.Div(className="filter-row", children=[
                                html.Div(className="filter-label", children=[html.H4("State")]),
                                html.Div(className="filter-dropdown", children=[
                                    drc.CustomDropdown(
                                        id="dropdown-state",
                                        options=[],
                                        searchable=False,
                                        placeholder="All..."
                                    ),
                                ]),
                            ]),

                            html.Div(className="filter-row", children=[
                                html.Div(className="filter-label", children=[html.H4("City")]),
                                html.Div(className="filter-dropdown", children=[
                                    drc.CustomDropdown(
                                        id="dropdown-city",
                                        options=[],
                                        searchable=False,
                                        placeholder="All..."
                                    ),
                                ]),
                            ]),

                            html.Div(className="filter-row", children=[
                                html.Div(className="filter-label", children=[html.H4("Unit Type")]),
                                html.Div(className="filter-dropdown", children=[
                                    drc.CustomDropdown(
                                        id="dropdown-type",
                                        options=[
                                            {"label": "Condo", "value": "CONDO"},
                                            {"label": "Rental", "value": "RENTAL"},
                                        ],
                                        searchable=False,
                                        placeholder="All..."
                                    ),
                                ]),
                            ]),

                            html.Div(className="filter-row", children=[
                                html.Div(className="filter-label", children=[html.H4("Bedroom Count")]),
                                html.Div(className="filter-dropdown", children=[
                                    drc.CustomDropdown(
                                        id="dropdown-br-count",
                                        options=[],
                                        searchable=False,
                                        placeholder="All..."
                                    ),
                                ]),
                            ]),

                            html.Div(className="filter-row", children=[
                                html.Div(className="filter-label", children=[html.H4("Bathroom Count")]),
                                html.Div(className="filter-dropdown", children=[
                                    drc.CustomDropdown(
                                        id="dropdown-bathroom-count",
                                        options=[],
                                        searchable=False,
                                        placeholder="All..."
                                    ),
                                ]),
                            ]),

                            html.Div(className="filter-row", children=[
                                html.Div(className="filter-label", children=[html.H4("Rating")]),
                                html.Div(className="filter-dropdown", children=[
                                    drc.CustomDropdown(
                                        id="dropdown-rating",
                                        options=[
                                            {"label": "4 Star +", "value": "4"},
                                            {"label": "3 Star +", "value": "3"},
                                            {"label": "2 Star +", "value": "2"},
                                            {"label": "1 Star +", "value": "1"},
                                            {"label": "Not Rated", "value": "0"},
                                        ],
                                        searchable=False,
                                        placeholder="All..."
                                    ),
                                ]),
                            ]),

                            html.Div(className="filter-row", children=[
                                html.Div(className="filter-label", children=[html.H4("Export")]),
                                html.Div(className="filter-dropdown", children=[
                                    drc.CustomDropdown(
                                        id="dropdown-export",
                                        options=[{"label": str(i), "value": i} for i in range(1, 17)] +
                                                [{"label": "ALL", "value": "ALL"}],
                                        searchable=False,
                                        placeholder="All..."
                                    ),
                                ]),
                            ]),

                            html.Div(className="filter-row", children=[
                                html.Div(className="filter-label", children=[html.H4("Tag")]),
                                html.Div(className="filter-dropdown", children=[
                                    dbc.Input(
                                        type="text",
                                        id="dropdown-tag",
                                        placeholder="All...",
                                        persistence=False,
                                        autocomplete="off",
                                        list="list-suggested-tags"
                                    ),
                                    html.Datalist(id="list-suggested-tags", children=[html.Option(value="empty")]),
                                ]),
                            ]),


                            html.Div(
                                id="area-slider-title",
                                style={'display': 'inline-block' ,'margin-top': '1px'},
                                children=[
                                    html.H3("Select Area Range.."),
                                ],
                            ),
                            dcc.RangeSlider(
                                id='range-area-slider',
                                marks={i: str(i) for i in range(0, 5000, 500)},
                                min=0,
                                max=5000,
                                value=[600, 2000],  # Default selected range
                                tooltip={"placement": "bottom", "always_visible": True}
                            ),
                            html.Div(
                                id="width-slider-title",
                                style={'display': 'inline-block', 'margin-top': '1px'},
                                children=[
                                    html.H3("Select Width Range.."),
                                ],
                            ),
                            dcc.RangeSlider(
                                id='range-width-slider',
                                marks={i: str(i) for i in range(10, 100, 10)},
                                min=10,
                                max=100,
                                value=[20,60],  # Default selected range
                                tooltip={"placement": "bottom", "always_visible": True}
                            ),
                            html.Div(
                                id="depth-slider-title",
                                style={'display': 'inline-block', 'margin-top': '1px'},
                                children=[
                                    html.H3("Select Depth Range.."),
                                ],
                            ),
                            dcc.RangeSlider(
                                id='range-depth-slider',
                                marks={i: str(i) for i in range(10,100,10)},
                                min=10,
                                max=100,
                                value=[20,60],  # Default selected range
                                tooltip={"placement": "bottom", "always_visible": True}
                            ),
                            dcc.ConfirmDialog( id='alert-no-similar-plans',message='There is no similar plan based on the selected filters 😔!! Displaying results without filters' ),
                            dcc.ConfirmDialog(id='alert-no-enclosure',
                                              message='Please select enclosure and door both to proceed further 😊'),
                            dcc.ConfirmDialog(id='alert-export-revit',

                                              message='Plan exported!! Please check Revit/Rhino 😊'),
                            dcc.ConfirmDialog(id='alert-tag-added',
                                              message='Tag added successfully 😊'),
                            dcc.ConfirmDialog(id='alert-rating-added',
                                              message='Rating added successfully 😊'),
                            html.Div(
                                id="button-group",
                                children=[
                                    html.Button(
                                        "RUN", id="button-run-operation"
                                    ),
                                    html.Button("RESET FILTERS", id="button-reset-filters"),
                                    html.Button("DOWNLOAD", id="button-download"),
                                    html.Button("EXPORT REVIT", id="button-export-revit"),
                                    html.Button("EXPORT RHINO", id="button-export-rhino"),
                                    html.Button("EXPORT PLANS", id="button-export-plans"),
                                    html.Button("TUTORIAL", id="button-tutorial"),
                                    html.Button("ANALYTICS", id="show-analytics-button"),
                                    dcc.Location(id='tutorial-link'),

                                ],
                            ),
                        ]
                    ),

                ],
            ),

        ],
    )


def analytics_layout():
    return html.Div( children=[
        dbc.Container([
            dbc.Row([
                html.Button('Show User Metrics', id='show-user-metrics', n_clicks=0),
            ]),
            dbc.Row([
                dcc.Loading([
                    html.Div(id='analytics-content')
                ],type='default',color='#deb522')
            ])
        ], style={'padding': '0px'})
    ],style={'backgroundColor': 'white', 'minHeight': '100vh','overflowY': 'scroll'})