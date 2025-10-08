import pathlib
import json
import cv2
import logging
import dash_bootstrap_components as dbc
import dash_reusable_components as drc
import dash_table
from dash import html


# [filename, image_signature, action_stack]
STORAGE_PLACEHOLDER = json.dumps(
    {"filename": None, "image_signature": None, "image": None, "action_stack": []}
)

INPUT_PLACEHOLDER = dbc.Container(
    [
        dbc.Row(
            [

                dbc.Col(
                    html.Div(
                        id="interactive-image",
                        className="interactive-image",
                    ),

                    width=10,
                )

            ],
            justify="center",
        ),
    ],
)