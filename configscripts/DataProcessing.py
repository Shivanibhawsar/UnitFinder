import plotly.graph_objects as go
import numpy as np
from plotly.subplots import make_subplots

# --- Original coordinates ---
coords = np.array([
    (71.532996856544912, 43.478790422485076),
    (71.533017800495941, 43.718790421571157),
    (48.449684555045081, 43.720804822385162),
    (48.447285150759555, 16.225656724805589),
    (71.530618396165778, 16.223642323991527),
    (71.531228801642925, 23.218373833037248),
    (60.052062178694626, 23.219375579304625),
    (60.052395699466445, 27.041242090695818),
    (62.364895690659495, 27.041040287001294),
    (62.365372837484102, 32.508740125452675),
    (71.532039469250378, 32.507940182879736)
])

# --- Bottom-left corner ---
x_bl_orig, y_bl_orig = coords.min(axis=0)

# --- Transform (keep output same) ---
transformed = coords - np.array([x_bl_orig, y_bl_orig])

# --- Shift input only if needed ---
min_coords = coords.min(axis=0)
shift_to_positive = np.where(min_coords < 0, min_coords, 0.0)
coords_shifted_for_plot = coords - shift_to_positive
bl_marker_shifted = np.array([x_bl_orig, y_bl_orig]) - shift_to_positive

# --- Enclosure coordinates ---
enclosure = np.array([
    (48.449684467778624, 43.719804822388966),
    (56.142906856448818, 43.719133462092941),
    (71.533017713229526, 43.717790421574989)
])

# --- Door location ---
door = np.array([59.853535107326564, 16.224661341731831])
door_transformed = door - np.array([x_bl_orig, y_bl_orig])

# --- Create traces ---
original_trace = go.Scatter(
    x=np.append(coords_shifted_for_plot[:,0], coords_shifted_for_plot[0,0]),
    y=np.append(coords_shifted_for_plot[:,1], coords_shifted_for_plot[0,1]),
    mode='lines+markers',
    fill='toself',
    name='Boundary',
    line=dict(color='royalblue', width=3),
    marker=dict(size=6, color='royalblue'),
    text=[f"({x:.2f},{y:.2f})" for x,y in coords]
)

bl_marker = go.Scatter(
    x=[bl_marker_shifted[0]],
    y=[bl_marker_shifted[1]],
    mode='markers+text',
    marker=dict(size=10, color='red', symbol='x'),
    text=["Reference Point"],
    textposition="bottom right",
    showlegend=False
)

transformed_trace = go.Scatter(
    x=np.append(transformed[:,0], transformed[0,0]),
    y=np.append(transformed[:,1], transformed[0,0]),
    mode='lines+markers',
    fill='toself',
    fillcolor='rgba(136,209,166,0.5)',
    name='Boundary (Transformed)',
    line=dict(color='green', width=3),
    marker=dict(size=6, color='green'),
    text=[f"({x:.2f},{y:.2f})" for x,y in coords]
)

transformed_bl_marker = go.Scatter(
    x=[0],
    y=[0],
    mode='markers+text',
    marker=dict(size=10, color='red', symbol='x'),
    text=["Reference Point"],
    textposition="bottom right",
    showlegend=False
)

# --- Build subplot figure ---
fig = make_subplots(rows=1, cols=2)

# Left plot
fig.add_trace(original_trace, row=1, col=1)
fig.add_trace(bl_marker, row=1, col=1)

# Right plot
fig.add_trace(transformed_trace, row=1, col=2)
fig.add_trace(transformed_bl_marker, row=1, col=2)

# --- Add door lines ---
door_line_x_orig = [door[0]-2, door[0]+2]
door_line_y_orig = [door[1], door[1]]
fig.add_shape(type="line", x0=door_line_x_orig[0], x1=door_line_x_orig[1],
              y0=door_line_y_orig[0], y1=door_line_y_orig[1],
              line=dict(color="red", width=4), xref="x1", yref="y1")

door_line_x_trans = [door_transformed[0]-2, door_transformed[0]+2]
door_line_y_trans = [door_transformed[1], door_transformed[1]]
fig.add_shape(type="line", x0=door_line_x_trans[0], x1=door_line_x_trans[1],
              y0=door_line_y_trans[0], y1=door_line_y_trans[1],
              line=dict(color="red", width=4), xref="x2", yref="y2")

# --- Add enclosure lines ---
fig.add_trace(go.Scatter(x=enclosure[:,0], y=enclosure[:,1], mode='lines',
                         line=dict(color='lightblue', width=3), name='Enclosure'),
              row=1, col=1)

enclosure_trans = enclosure - np.array([x_bl_orig, y_bl_orig])
fig.add_trace(go.Scatter(x=enclosure_trans[:,0], y=enclosure_trans[:,1], mode='lines',
                         line=dict(color='lightblue', width=3), name='Enclosure'),
              row=1, col=2)

# --- Add invisible traces for Door legend ---
fig.add_trace(go.Scatter(x=[None], y=[None], mode='lines',
                         line=dict(color='red', width=4), name='Door'))

# --- Compute axis ranges ---
max_x = max(coords_shifted_for_plot[:,0].max(), transformed[:,0].max())
max_y = max(coords_shifted_for_plot[:,1].max(), transformed[:,1].max())
x_max_rounded = np.ceil(max_x/10)*10
y_max_rounded = np.ceil(max_y/10)*10
x_ticks = np.arange(0, x_max_rounded+10, 10)
y_ticks = np.arange(0, y_max_rounded+10, 10)

for col in [1,2]:
    fig.update_xaxes(range=[0,x_max_rounded], tickvals=x_ticks, row=1,col=col,
                     ticklabelposition="outside", ticks="outside",
                     tickcolor="lightgray", ticklen=15)
    fig.update_yaxes(range=[0,y_max_rounded], tickvals=y_ticks, row=1,col=col,
                     ticklabelposition="outside", ticks="outside",
                     tickcolor="lightgray", ticklen=15)
    fig.update_xaxes(scaleanchor=f"y{col}", row=1,col=col)

fig.update_layout(
    showlegend=True,
    autosize=False,
    height=750,
    width=1250,
    template="plotly_white",
    margin=dict(l=80,r=40,t=80,b=80),
)
fig.update_yaxes(constrain="domain")
fig.update_xaxes(constrain="domain")

fig.write_image("coords_plot_with_legend.png", scale=3)
fig.show()
