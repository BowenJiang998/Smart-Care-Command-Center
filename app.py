# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 11/18/2026 
# Description: This file runs a dashboard where users enter a seed, view each building’s activity and caregiver response, and look up travel times between buildings.

import random

from dash import Dash, Input, Output, State, ctx, dcc, html
from simulation import simulate_response
from Dataloader import load_events
from distance import NAMES, format_time, travel_time


# Load the CSV data once and keep the filenames for random assignment.
events = load_events()
recording_names = sorted(events["source_file"].unique())

# Show each location's name but pass its index to travel_time().
location_options = []
for house in range(len(NAMES)):
    location_options.append({"label": NAMES[house], "value": house})

app = Dash(__name__)
app.title = "Smart Care Command Center"

# Keep the page styles here so the app runs from a single GUI file.
app.index_string = app.index_string.replace("</head>", """
<style>
* { box-sizing: border-box; }
body { margin: 0; background: #f4f8fc; color: #19334d; font: 16px/1.5 Inter, Arial, sans-serif; }
main { max-width: 1080px; margin: auto; padding: 32px 20px; }
header { background: #123b68; color: white; padding: 28px 32px; border-radius: 16px;
         border-left: 7px solid #70b9ff; }
h1 { margin: 0; font-size: clamp(26px, 4vw, 40px); line-height: 1.15; }
h2 { margin: 0 0 14px; font-size: 22px; }
h3 { font-size: 16px; }
section { background: white; border: 1px solid #cbdceb; border-radius: 14px; padding: 24px; margin-top: 16px; }
label { display: block; font-weight: 600; margin: 12px 0 5px; }
.controls { display: flex; flex-wrap: wrap; align-items: end; gap: 10px; }
.controls label { margin-top: 0; }
#seed, button { font: inherit; border: 1px solid #aabfd4; border-radius: 7px; padding: 9px 14px; }
.seed-field { width: 350px; max-width: 100%; min-width: 0; }
.seed-field .dash-input-container { width: 100%; max-width: 100%; }
#seed { width: 100%; min-width: 0; flex: 1; color: #19334d; }
button { cursor: pointer; background: white; color: #174578; font-weight: 600; }
#refresh { background: #165da4; color: white; }
button:hover { filter: brightness(.94); }
:focus-visible { outline: 3px solid #3479b6; outline-offset: 2px; }
.columns { display: grid; grid-template-columns: 1.6fr 1fr; gap: 16px; align-items: start; }
.columns section { min-width: 0; }
#recording-output h2 { margin-top: 22px; }
#scenario-label, #travel-time-output { margin-bottom: 0; }
#recording-output ul { background: #eff7ff; border-left: 3px solid #3984c9; padding: 12px 32px; }
details { overflow-x: auto; border-top: 1px solid #cbdceb; padding-top: 10px; }
summary { cursor: pointer; font-weight: 600; }
table { border-collapse: collapse; width: 100%; margin-top: 12px; font-size: 14px; }
td, th { text-align: left; padding: 7px; border-bottom: 1px solid #d6e2ee; }
th, tbody tr:nth-child(even) { background: #f5f9fd; }
@media (max-width: 720px) { .columns { grid-template-columns: 1fr; gap: 0; } }
</style></head>""")

app.layout = html.Main([
    html.Header(html.H1("Smart Care Command Center")),
    dcc.Store(id="sequence", storage_type="session"),
    dcc.Store(id="assignments"),
    html.Section([
        html.Div([
            html.Div([
                html.Label("Scenario seed", htmlFor="seed"),
                dcc.Input(id="seed", type="number", placeholder="Enter a whole number",
                          step=1, debounce=True),
            ], className="seed-field"),
            html.Button("Refresh scenario", id="refresh", n_clicks=0),
            html.Button("Restart sequence", id="restart", n_clicks=0),
        ], className="controls"),
        html.P(id="scenario-label", role="status"),
    ]),
    html.Div([
        html.Section([
            html.Label("Resident building", htmlFor="building"),
            # Building 0 is the caregiver's starting location.
            dcc.Dropdown(id="building", options=location_options[1:], value=2, clearable=False),
            html.Div(id="recording-output"),
        ]),
        html.Section([
            html.H2("Travel Time Lookup"),
            html.Label("From", htmlFor="from-house"),
            dcc.Dropdown(id="from-house", options=location_options),
            html.Label("To", htmlFor="to-house"),
            dcc.Dropdown(id="to-house", options=location_options),
            html.P(id="travel-time-output"),
        ]),
    ], className="columns"),
])
# Recreate the seeded draws up through the requested scenario.
def assign_recordings(seed, scenario):
    generator = random.Random(seed)
    resident_count = len(NAMES) - 1
    for _ in range(scenario):
        assignments = generator.sample(recording_names, resident_count)
    return assignments


@app.callback(
    Output("seed", "value"),
    Output("sequence", "data"),
    Output("assignments", "data"),
    Output("scenario-label", "children"),
    Input("seed", "value"),
    Input("restart", "n_clicks"),
    Input("refresh", "n_clicks"),
    State("sequence", "data"),
)
def show_scenario(seed, restart_clicks, refresh_clicks, previous):
    # A new seed or a restart begins at scenario 1.
    scenario = 1
    if ctx.triggered_id is None and previous:
        # Refreshing the tab restores the seed and advances one scenario.
        seed = previous["seed"]
        scenario = previous["scenario"] + 1

    elif ctx.triggered_id == "refresh" and previous and seed == previous["seed"]:
        scenario = previous["scenario"] + 1

    if seed is None or int(seed) != seed:
        return seed, None, [], "Enter a whole-number seed and press Enter to start."

    seed = int(seed)
    sequence = {"seed": seed, "scenario": scenario}
    assignments = assign_recordings(seed, scenario)
    return seed, sequence, assignments, f"Seed {seed} · Scenario {scenario}"


# Switching buildings reads from the same list until a new scenario starts.
@app.callback(
    Output("recording-output", "children"),
    Input("assignments", "data"),
    Input("building", "value"),
)
def show_recording(assignments, building):
    if not assignments or building is None:
        return []

    # Building 1 uses the first recording in the list (index 0).
    filename = assignments[building - 1]

    # Run the simulation once for the selected recording and resident building.
    result = simulate_response(events, filename, building)
    selected_events = result["replayed_events"]
    status = result["result"]
    report = [
        html.H2(f"Recording result for {result['building']}"),
        html.P(f"Assigned recording: {filename}"),
        html.P(f"Activity: {result['activity']} | Detector result: {status}"),
    ]

    if status == "Error" or status == "Review":
        report.append(html.P(f"Priority: {result['priority']}"))
        # These three times are measured from the start of the recording.
        report.append(html.H3("Time since recording started (min:sec)"))
        report.append(html.Ul([
            html.Li(f"{format_time(round(result['alert_seconds']))} — Alert triggered"),
            html.Li(f"{format_time(round(result['dispatch_seconds']))} — Caregiver dispatched"),
            html.Li(f"{format_time(round(result['arrival_seconds']))} — Caregiver arrived"),
        ]))
        duration = format_time(round(result["response_seconds"]))
        report.append(html.P(f"Time from alert to arrival: {duration} (min:sec)"))
    elif status == "Unknown":
        report.append(html.P("No detection rule for this activity. No caregiver dispatched."))
    else:
        report.append(html.P("No alert detected. No caregiver dispatched."))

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
    report.append(html.Details([html.Summary(f"View {len(rows)} sensor events"), table]))
    return report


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
