def make_donut_chart(data, names_col, values_col, title, legend_title):
    fig = px.pie(
        data,
        names=names_col,
        values=values_col,
        hole=0.5,
        color_discrete_sequence=px.colors.qualitative.Pastel
    )

    fig.update_traces(
        textinfo="percent+label",
        hoverinfo="label+value+percent",
        marker=dict(line=dict(color="white", width=2)),  # ✅ White lines between slices
        pull=[0.02] * len(data),
        textfont=dict(size=18, color="black", family="Arial Black")
    )

    fig.update_layout(
        showlegend=False,
        font=dict(family="Arial", size=14),
        margin=dict(t=40, b=40, l=0, r=120),
        paper_bgcolor="white",  # ✅ white background
        plot_bgcolor="white",
    )
    return fig
def create_charts():
    import plotly.express as px
    import plotly.io as pio



    # Fake data for each chart
    rating_data = {"Rating": ["5", "4", "3", "2", "1", "Not Rated"], "Count": [45, 30, 20, 10, 5, 15]}
    state_data = {"State": ["New Jersey", "New York", "Georgia", "Pennsylvania", "Washington DC"],
                  "Count": [50, 70, 20, 40, 15]}
    unit_data = {"Unit Type": ["Condo", "Rental"], "Count": [60, 90]}
    project_data = {"Project": [
        "1552_NorthernLiberties", "1249_550TenthAVE", "1586_8_Carlisle_NYC",
        "1595_808Pavonia", "1645_45BroadSt", "1527_2501QueensPlazaNorth", "1269_Square 696"
    ], "Count": [20, 30, 25, 15, 18, 10, 12]}
    bedroom_data = {"Bedroom": ["1BR", "2BR", "3BR", "1.5BR", "STUDIO"], "Count": [40, 35, 25, 10, 15]}

    # Create charts
    rating_chart = make_donut_chart(rating_data, "Rating", "Count", "Distribution of Ratings", "Rating")
    state_chart = make_donut_chart(state_data, "State", "Count", "Projects by State", "State")
    unit_chart = make_donut_chart(unit_data, "Unit Type", "Count", "Unit Type Distribution", "Unit Type")
    project_chart = make_donut_chart(project_data, "Project", "Count", "Projects Distribution", "Project")
    bedroom_chart = make_donut_chart(bedroom_data, "Bedroom", "Count", "Bedrooms Distribution", "Bedroom")

    # Show in browser
    rating_chart.show()
    state_chart.show()
    unit_chart.show()
    project_chart.show()
    bedroom_chart.show()

    # Example: Save one chart
    pio.write_image(rating_chart, "rating_chart.png", width=1200, height=800, scale=3)
    pio.write_image(state_chart, "state_chart.png", width=1200, height=800, scale=3)
    pio.write_image(unit_chart, "unit_chart.png", width=1200, height=800, scale=3)
    pio.write_image(project_chart, "project_chart.png", width=1200, height=800, scale=3)
    pio.write_image(bedroom_chart, "bedroom_chart.png", width=1200, height=800, scale=3)

def piechart(pie_df):

    pie_df = pie_df[pie_df['user_id'] != 'shbhawsar']
    pie_df = pie_df[pie_df['user_id'] != 'sunlee']
    pie_chart = px.pie(
        pie_df,
        names='user_id',
        values='total_runs',
        hole=0.5,
        color_discrete_sequence=px.colors.qualitative.Pastel  # Soft pastel colors
    )

    pie_chart.update_traces(
        textinfo='percent+label',
        textfont=dict(size=18, color="black", family="Arial Black"),
        hoverinfo='label+value+percent',
        marker=dict(
            line=dict(color='white', width=2)  # ✅ White separator lines
        ),
        pull=[0.02] * len(pie_df)
    )

    pie_chart.update_layout(

        legend_title_text='User ID',
        showlegend=False,
        font=dict(family="Arial", size=14),
        margin=dict(t=40, b=40, l=0, r=120),  # extra right margin for legend space
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)'
    )

    return pie_chart

import plotly.express as px

def barchart(bar_df):
    bar_df['date_str'] = bar_df['date'].apply(lambda x: x.strftime('%d %B %Y'))

    bar_chart = px.bar(
        bar_df,
        x='date_str',
        y='run_count',
        labels={'date_str': 'Date', 'run_count': 'Run Count'},
        text='run_count'  # optional: display value on bars
    )

    # Update bar styling and layout
    bar_chart.update_traces(
        marker=dict(color='skyblue', line=dict(color='black', width=2)),  # black border with width 2
        textposition='outside'
    )

    bar_chart.update_layout(
        xaxis_tickangle=-45,
        xaxis_title='Date',
        yaxis_title='Number of Runs',
        margin=dict(t=40, b=100),
        height=600,
        font=dict(family="Arial", size=16, color="black"),  # bigger, dark black labels
        title_font=dict(size=20, color='black')  # bigger, dark black title
    )

    return bar_chart

def barchart_userwise(df):
    # Convert timestamp to full readable date
    df['date_str'] = df['timestamp'].dt.strftime('%d %B %Y')

    # Group by date and user
    bar_df = df.groupby(['date_str', 'user_id']).size().reset_index(name='run_count')

    # 🔍 OPTIONAL: Filter out any rows with zero runs (defensive)
    bar_df = bar_df[bar_df['run_count'] > 0]

    # Create grouped bar chart
    bar_chart = px.bar(
        bar_df,
        x='date_str',
        y='run_count',
        color='user_id',
        barmode='group',
        labels={'date_str': 'Date', 'run_count': 'Run Count', 'user_id': 'User'}
    )

    bar_chart.update_layout(
        xaxis_tickangle=-45,
        xaxis_title='Date',
        yaxis_title='Number of Runs',
        legend_title='User',
        margin=dict(t=40, b=100)
    )

    return bar_chart


import plotly.io as pio

def save_charts(pie_chart, bar_chart):
    pie_chart.update_layout(
        paper_bgcolor="white",
        plot_bgcolor="white"
    )

    # Force white background for bar chart
    bar_chart.update_layout(
        paper_bgcolor="white",
        plot_bgcolor="white"
    )
    # Save pie chart as high-quality image
    pio.write_image(
        pie_chart,
        "pie_chart.png",
        format='png',
        width=1200,   # high resolution width
        height=800,   # high resolution height
        scale=3       # scale factor for better clarity
    )

    # Save bar chart as high-quality image
    pio.write_image(
        bar_chart,
        "bar_chart.png",
        format='png',
        width=1800,
        height=900,
        scale=3
    )

    print("Charts saved as pie_chart.png and bar_chart.png")
