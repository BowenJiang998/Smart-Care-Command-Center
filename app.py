# Description: This program displays sensor events and looks up travel times between locations.

from dash import Dash, Input, Output, dcc, html
from Dataloader import load_events
from distance import NAMES, format_time, travel_time


# Load the CSV data once and use the filenames as dropdown choices.
events = load_events()
recording_names = sorted(events["source_file"].unique())

# Show each location's name but pass its index to travel_time().
location_options = []
for house in range(len(NAMES)):
    location_options.append({"label": NAMES[house], "value": house})

app = Dash(__name__)
app.title = "Smart Care Command Center"

app.layout = html.Div([
    html.H1("Smart Care Command Center"),
    html.Label("Sensor recording", htmlFor="recording"),
    dcc.Dropdown(
        id="recording",
        options=recording_names,
        placeholder="Choose a CSV recording",
    ),
    html.Div(id="recording-output"),
    html.Hr(),
    html.H2("Travel Time Lookup"),
    html.Label("From", htmlFor="from-house"),
    dcc.Dropdown(id="from-house", options=location_options),
    html.Label("To", htmlFor="to-house"),
    dcc.Dropdown(id="to-house", options=location_options),
    html.P(id="travel-time-output"),
])


# Dash runs this function whenever the dropdown selection changes.
@app.callback(
    Output("recording-output", "children"),
    Input("recording", "value"),
)
def show_recording(filename):
    if filename is None:
        return html.P("Choose a recording to view its sensor events.")

    # Keep the rows for this recording and sort them by time.
    selected_events = events[events["source_file"] == filename]
    selected_events = selected_events.sort_values("timestamp", kind="stable")

    header = html.Tr([
        html.Th("Date"),
        html.Th("Time"),
        html.Th("Sensor"),
        html.Th("Message"),
    ])

    # Add one table row for each sensor event.
    rows = []
    for index, event in selected_events.fillna("").iterrows():
        rows.append(html.Tr([
            html.Td(str(event["date"])),
            html.Td(str(event["time"])),
            html.Td(str(event["sensor"])),
            html.Td(str(event["message"])),
        ]))

    table = html.Table([html.Thead(header), html.Tbody(rows)])
    return [html.P(f"{len(rows)} sensor events"), table]


# Update the travel time when either location changes.
@app.callback(
    Output("travel-time-output", "children"),
    Input("from-house", "value"),
    Input("to-house", "value"),
)
def show_travel_time(from_house, to_house):
    # None means no selection. Index 0 is the caregiver's house.
    if from_house is None or to_house is None:
        return "Choose a starting location and a destination."

    seconds = travel_time(from_house, to_house)
    return f"Travel time: {format_time(seconds)}"


if __name__ == "__main__":
    app.run()
