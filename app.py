from dash import Dash, Input, Output, dcc, html

from Dataloader import load_events


# Load the CSVs once. The dropdown uses the filenames from the loader.
events = load_events()
recording_names = sorted(events["source_file"].unique())
columns = ["date", "time", "sensor", "message"]

app = Dash(__name__)
app.title = "Smart Care Command Center"

app.layout = html.Main(
    [
        html.H1("Smart Care Command Center"),
        html.Label("Sensor recording", htmlFor="recording"),
        dcc.Dropdown(
            id="recording",
            options=recording_names,
            placeholder="Choose a CSV recording",
        ),
        html.Div(id="recording-output", style={"marginTop": "20px"}),
    ],
    style={"maxWidth": "760px", "margin": "40px auto", "padding": "0 16px",
           "fontFamily": "Arial, sans-serif"},
)


# Dash calls this function whenever the selected recording changes.
@app.callback(
    Output("recording-output", "children"),
    Input("recording", "value"),
)
def show_recording(selected_recording):
    if selected_recording is None:
        return html.P("Choose a recording to view its sensor events.")

    # Keep only the events from the selected file and show them in time order.
    matching_events = events[events["source_file"] == selected_recording]
    matching_events = matching_events.sort_values("timestamp", kind="stable")
    displayed_events = matching_events[columns].fillna("")

    headings = []
    for column in columns:
        headings.append(html.Th(column.title(), style={"textAlign": "left"}))

    rows = []
    for event in displayed_events.itertuples(index=False, name=None):
        cells = []
        for value in event:
            cells.append(html.Td(str(value), style={"padding": "6px 0"}))
        rows.append(html.Tr(cells))

    table = html.Table(
        [html.Thead(html.Tr(headings)), html.Tbody(rows)],
        style={"width": "100%"},
    )
    return [html.P(f"{len(rows):,} sensor events"), table]


if __name__ == "__main__":
    app.run()
