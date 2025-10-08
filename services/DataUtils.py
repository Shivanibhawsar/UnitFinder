import ast
import math
from io import BytesIO

import cv2
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import TableStyle, Table

import constants
import base64
import dash_reusable_components as drc
import re
from dash import dash_table
from reportlab.lib.pagesizes import letter, A4, A3, A0
from reportlab.pdfgen import canvas
from PIL import Image
import math
from reportlab.lib import colors
import tempfile
from flask import send_file
import zipfile
import os
import re
import pandas as pd
def extract_elements(set_str):
    set_obj = ast.literal_eval(set_str)
    return set_obj


def fetch_data_from_repository(similar_designs):
    image_list = []
    # Display the similar boundary images
    for index in similar_designs:
        image_path = constants.DATA_REPO + "PLAN" + str(index) + '\\PLAN.png'
        img = cv2.imread(image_path)
        #img = cv2.resize(img, (650, 400))
        _, buffer = cv2.imencode('.png', img)
        img = base64.b64encode(buffer).decode('utf-8')
        img = drc.b64_to_pil(img)
        image_list.append(img)

    return image_list


def get_common_plans(list1, list2):
    set2 = set(list2)
    common_elements = [elem for elem in list1 if elem in set2]
    return list(common_elements)

def custom_sort_key(s):
    # Attempt to find the leading number using regular expression
    match = re.match(r'(\d+)', s)
    if match:
        return (int(match.group()), s)
    else:
        return (float('inf'), s)



def feet_inch_to_float(value):
    match = re.match(r"(\d+)'(?:-(\d+)\")?", value)
    if match:
        feet = int(match.group(1))
        inches = int(match.group(2)) if match.group(2) else 0
        return feet + inches / 12
    return None


def show_plan_data(current_plan_id, data):
    plan_data = data.iloc[current_plan_id-1]
    tags = list(plan_data[constants.TAGS])

    max_length = 5

    ui_tags = tags[:max_length] + [''] * (abs(max_length - len(tags)))
    tag_string = ','.join(tags)
    plan_info = {
        'INFO': [constants.PROJECT,
                    constants.CD_COMPLETION,
                    constants.UNIT_TYPE,
                    constants.PLAN_ID,
                    constants.BUILDING_CODE,
                     constants.STATE,
                     constants.CITY,
                 constants.BR_NUMBER,
                 constants.BATHROOM_NUMBER,
                 constants.AREA,
                 constants.WIDTH,
                 constants.LENGTH,
                 constants.TAGS
                 ],
        'DATA': [plan_data[constants.PROJECT],
                    str(plan_data[constants.CD_COMPLETION]),
                    plan_data[constants.UNIT_TYPE],
                    str(plan_data[constants.PLAN_ID]),
                    str(plan_data[constants.BUILDING_CODE]),
                 plan_data[constants.STATE],
                 plan_data[constants.CITY],
                 str(plan_data[constants.BR_NUMBER]),
                 str(plan_data[constants.BATHROOM_NUMBER]),
                 str(plan_data[constants.AREA]),
                 str(plan_data[constants.WIDTH]),
                 str(plan_data[constants.LENGTH]),
                 tag_string
                ],
    }
    table = dash_table.DataTable(
        id='table',
        columns=[
            {'id': 'INFO'},
            {'id': 'DATA'}
        ],
        data=[{'INFO': i, 'DATA': d} for i, d in zip(plan_info['INFO'], plan_info['DATA'])],
        style_header={'display': 'none'},
        style_cell={
            'height': 'auto',
            'minWidth': '0px', 'width': '1px', 'maxWidth': '1px',
            'textAlign': 'center',
            'font-family': 'Open Sans, sans-serif',
            'font-weight': 600,
            'fontSize': '12px',
            'border': '1px solid black',
            'whiteSpace': 'normal',  # Allow wrapping text
        }
    )

    return table

def save_plan_to_pdf(image_path, output_pdf_path):
    # Open the image using PIL
    image = Image.open(image_path)

    # Get the dimensions of the PDF page
    page_width, page_height = A3

    # Calculate the aspect ratio of the image
    image_width, image_height = image.size

    x = (page_width - image_width) / 2
    y = (page_height - image_height) / 2

    # Create a PDF file
    c = canvas.Canvas(output_pdf_path, pagesize=A3)
    # Draw the image on the PDF canvas, fitting it to the page
    c.drawImage(image_path, x, y, width=image_width, height=image_height)

    # Save the PDF file
    c.save()


def add_summary_page(c, plan_list, plan_index_list, plan_collection, max_plans=16, columns=4):
    """
    Adds a summary grid page for top-rated plans.
    Assumes plan_list and plan_index_list are already sorted by rating descending.
    """

    # Take top max_plans
    top_plans = list(zip(plan_list, plan_index_list))[:max_plans]

    page_width, page_height = A3
    margin = 40
    padding = 20
    rows = math.ceil(len(top_plans) / columns)

    available_width = page_width - margin * 2 - padding * (columns - 1)
    available_height = page_height - margin * 2 - padding * (rows - 1) - 40 * rows
    image_max_width = available_width / columns
    image_max_height = available_height / rows

    x_positions = [margin + i * (image_max_width + padding) for i in range(columns)]
    y_start = page_height - margin - image_max_height

    for idx, (b64_string, plan_id) in enumerate(top_plans):
        col = idx % columns
        row = idx // columns

        # Decode image
        if b64_string.startswith("data:image"):
            b64_string = b64_string.split(",")[1]
        image_data = base64.b64decode(b64_string)
        pil_image = Image.open(BytesIO(image_data))
        img_reader = ImageReader(pil_image)

        scale = min(image_max_width / pil_image.width, image_max_height / pil_image.height)
        draw_width = pil_image.width * scale
        draw_height = pil_image.height * scale

        img_x = x_positions[col]
        img_y = y_start - row * (image_max_height + padding + 30)

        c.drawImage(img_reader, img_x, img_y, width=draw_width, height=draw_height, mask='auto')

        # Fetch PLAN ID and Rating
        plan_data_doc = plan_collection.find_one({"_id": str(plan_id)})
        plan_id_text = plan_data_doc.get("_id", plan_id) if plan_data_doc else plan_id
        rating = plan_data_doc.get("rating", 0) if plan_data_doc else 0

        # Draw PLAN ID
        text_y = img_y - 14
        c.setFont("Helvetica-Bold", 10)
        c.setFillColor(colors.black)
        c.drawString(img_x, text_y, f"PLAN ID: {plan_id_text}")

        # Draw Rating
        text_y -= 12
        c.setFont("Helvetica-Bold", 10)
        c.drawString(img_x, text_y, f"Rating: {rating}/5")

    c.showPage()

def draw_rating_stars(c, rating, rating_count, x, y, star_size=18, gap=2, count_font_size=None):
    """
    Draw rating stars (yellow) and count below stars at position x, y
    """
    pdfmetrics.registerFont(TTFont('DejaVuSans', 'assets/fonts/DejaVuSans.ttf'))
    pdfmetrics.registerFont(TTFont('DejaVuSans-Bold', 'assets/fonts/DejaVuSans-Bold.ttf'))


    if count_font_size is None:
        count_font_size = int(star_size * 0.6)  # smaller than stars

    full_star = "★"
    empty_star = "☆"

    full_stars = int(math.floor(rating))
    half_star = rating - full_stars >= 0.5

    # Draw full stars
    c.setFont("DejaVuSans-Bold", star_size)
    c.setFillColor(colors.yellow)
    for i in range(full_stars):
        c.drawString(x + i * (star_size + gap), y, full_star)

    # Half star
    if half_star:
        c.drawString(x + full_stars * (star_size + gap), y, "★")

    # Empty stars
    remaining = 5 - full_stars - (1 if half_star else 0)
    c.setFillColor(colors.gray)
    for i in range(remaining):
        c.drawString(x + (full_stars + (1 if half_star else 0) + i) * (star_size + gap), y, empty_star)

    # Draw rating count below stars
    c.setFont("DejaVuSans", count_font_size)
    c.setFillColor(colors.black)
    text_x = x
    text_y = y - count_font_size - 4  # a bit of gap below stars
    c.drawString(text_x, text_y, f"Rated by {int(rating_count)} Users")


def add_plan_to_pdf(c, b64_string, plan_id, plan_collection):
    # ===== 1. Decode image =====
    if b64_string.startswith("data:image"):
        b64_string = b64_string.split(",")[1]

    image_data = base64.b64decode(b64_string)
    pil_image = Image.open(BytesIO(image_data))
    img_reader = ImageReader(pil_image)

    # ===== 2. Fetch plan data =====
    plan_data_doc = plan_collection.find_one({"_id": str(plan_id)}) or {}

    # Prepare table
    table_data = [["Field", "Value"]]
    skip_fields = {"enclosure", "id", "outline", "door", "rating", "rating_count"}
    for field, value in plan_data_doc.items():
        if field in skip_fields:
            continue
        field_name = "PLAN ID" if field == "_id" else field.replace("_", " ").title()
        if isinstance(value, list):
            value = ", ".join(str(v) for v in value)
        table_data.append([field_name, value])

    table = Table(table_data, colWidths=[100, 150])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.grey),
        ('TEXTCOLOR',(0,0),(-1,0),colors.whitesmoke),
        ('ALIGN',(0,0),(-1,-1),'LEFT'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,0), 6),
        ('GRID', (0,0), (-1,-1), 0.5, colors.black),
    ]))

    page_width, page_height = A3
    margin = 40

    # ===== 3. Draw image as background =====
    img_width, img_height = pil_image.size
    scale = min((page_width - 2*margin) / img_width, (page_height - 2*margin) / img_height) * 1.1
    draw_width = img_width * scale
    draw_height = img_height * scale
    img_x = (page_width - draw_width) / 2
    img_y = (page_height - draw_height) / 2
    c.drawImage(img_reader, img_x, img_y, width=draw_width, height=draw_height, mask='auto')

    # ===== 4. Draw table =====
    table_width, table_height = table.wrap(0, 0)
    table_x = margin
    table_y = page_height - margin - table_height - 20  # top margin
    table.drawOn(c, table_x, table_y)

    # ===== 5. Draw rating stars below table =====
    rating = plan_data_doc.get("rating", 0)
    rating_count = plan_data_doc.get("rating_count", 0)

    # Position stars just below table with some gap
    stars_x = table_x
    stars_y = table_y - 50  # 30 units gap
    draw_rating_stars(c, rating, rating_count, x=stars_x, y=stars_y, star_size=40, gap=4)

    c.showPage()

def generate_plan_link(plan_id):
    plan_path = constants.DATA_REPO + "PLAN" + plan_id + '\\PLAN.png'
    base_path = constants.DATA_REPO
    plan_folder_path = os.path.join(base_path, "PLAN" + str(plan_id))
    # Create a temporary directory to store the files for zipping
    temp_dir = tempfile.mkdtemp()

    pdf_file_path = os.path.join(temp_dir, f"PLAN{plan_id}.pdf")
    # Generate the PDF file
    save_plan_to_pdf(plan_path, pdf_file_path)
    # Creating a zip file with ZIP64 extensions enabled
    zip_file_path = os.path.join(temp_dir, f"PLAN{plan_id}_files.zip")
    with zipfile.ZipFile(zip_file_path, 'w', zipfile.ZIP_DEFLATED, allowZip64=True) as zipf:
        for root, dirs, files in os.walk(plan_folder_path):
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, plan_folder_path)
                zipf.write(file_path, arcname)

        # Add the PDF file to the zip archive
        zipf.write(pdf_file_path, f"PLAN{plan_id}.pdf")

    # Return the path to the zip file

    return zip_file_path

def get_plan_data(collection):
    plan_data_cursor = collection.find()
    return pd.DataFrame(list(plan_data_cursor))

