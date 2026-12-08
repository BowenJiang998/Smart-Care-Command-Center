"""AI-assisted GUI only. """
from datetime import date
from pathlib import Path
import json

from dash import Dash, Input, Output, State, ctx, dcc, html, no_update
from dash.exceptions import PreventUpdate

from frontend_adapter import report_for_display

HERE = Path(__file__).resolve().parent
app = Dash(__name__, assets_folder=str(HERE / "frontend_assets"),
           title="Smart Care | Neighborhood")
_simulation = None


def get_simulation():
    global _simulation
    if _simulation is None:
        from neighborhood_simulation_class import DailySimulation
        _simulation = DailySimulation()
    return _simulation


app.layout = html.Main([
    html.Header([
        html.Div([html.Div("SMART CARE / SIMULATION LAB", className="eyebrow"),
                  html.H1("Care in motion"),
                  html.P("44 buildings. One shared timeline. Your team's dispatch decisions.")]),
        html.Span("RECORDED SCENARIO PLAYBACK", className="header-tag"),
    ]),
    html.Section([
        html.Div([html.Label("Scenario date", htmlFor="day"),
                  dcc.DatePickerSingle(id="day", date=date.today(), display_format="YYYY-MM-DD")], className="field"),
        html.Div([html.Label("Care robots", htmlFor="fleet"),
                  dcc.Input(id="fleet", type="number", value=1, min=1, max=44, step=1)], className="field small"),
        html.Div([html.Label("Demand", htmlFor="demand"),
                  dcc.Dropdown(id="demand", value="normal", clearable=False,
                               options={"normal": "Normal · 24h", "high": "High · 8h", "peak": "Peak · 4h"})], className="field"),
        html.Button("Run scenario", id="run", n_clicks=0, className="primary"),
        html.Button("New scenario, same settings", id="repeat", n_clicks=0, disabled=True),
    ], className="toolbar"),
    html.P("To compare staffing, change the robot count and run the same date. New scenario changes the activities.", className="hint"),
    html.Div(id="message", role="status"),
    dcc.Loading(html.Div(id="run-label", className="run-label"), type="dot"),
    html.Section([
        html.Div([html.Label("View policy", htmlFor="policy"),
                  dcc.Dropdown(id="policy", value="first_come", clearable=False,
                               options={"first_come": "First come", "urgency_first": "Urgency first",
                                        "closest_first": "Closest first", "deadline_first": "Deadline first"})], className="field"),
        html.Div(id="playback-controls", className="playback"),
    ], className="toolbar"),
    html.Div(id="metrics", className="metrics"),
    html.Div([
        html.Section([
            html.Div([html.H2("Neighborhood playback"), html.Span(id="playback-clock")], className="section-title"),
            html.Div(id="neighborhood-scene", className="scene"),
            html.P("P1 highest · P2 high · P3 medium. Blue outlines show active trips. Click a building for its activities.", className="hint"),
            html.P("Motion follows the team's road paths. Position between supplied departure and arrival times is visual interpolation; it does not model traffic or collisions.", className="hint"),
        ], className="map-panel"),
        html.Aside([
            html.H2("At this playback time"), html.Div(id="queue-summary"),
            html.Div(id="playback-queue", className="queue"),
        ], className="queue-panel"),
    ], className="stage"),
    html.Section([html.H2("Fleet status"), html.Div(id="fleet-status", className="fleet-status")]),
    html.Section([html.H2("Building inspector"), html.Div(id="building-inspector", children="Click any numbered building on the map.")]),
    html.Section([
        html.Div([html.H2("Completed-run policy comparison"),
                  html.Button("Download displayed run", id="export", disabled=True)], className="section-title"),
        html.P("These are final results for the complete run, not counters for the playback time. Failure rate means late arrivals / dispatched visits.", className="hint"),
        html.Div(id="comparison", className="table-scroll"),
    ]),
    html.Details([
        html.Summary("Model scope and data sources"),
        html.P("The existing DailySimulation supplies schedules, assignments, priorities and timings. "
               "Existing scoring supplies arrival targets and late rates. This GUI only presents those results. "
               "No demo movements are substituted on errors."),
        html.P("The current model uses a circular road network, not apartment floors or an elevator. "
               "It does not implement routine rounds or timed escalation. Unknown activities do not create dispatches."),
    ]),
    dcc.Store(id="current-run"), dcc.Store(id="display-data"),
    dcc.Download(id="download"), html.Div(id="animation-sink", hidden=True),
])


@app.callback(Output("current-run", "data"), Output("message", "children"),
              Input("run", "n_clicks"), Input("repeat", "n_clicks"),
              State("day", "date"), State("fleet", "value"), State("demand", "value"),
              State("current-run", "data"), prevent_initial_call=True,
              running=[(Output("run", "disabled"), True, False)])
def run_scenario(run_clicks, repeat_clicks, day, count, demand, previous):
    repeat = ctx.triggered_id == "repeat"
    if repeat and not previous:
        raise PreventUpdate
    if not repeat and (not isinstance(count, (int, float)) or count != int(count) or not 1 <= count <= 44):
        return no_update, "Choose a whole number of robots from 1 to 44."
    if not day:
        return no_update, "Choose a scenario date."
    if repeat:
        day, count, demand = previous["day"], previous["robot_count"], previous["demand_level"]
    try:
        # Call the team's public API unchanged. No scheduling or dispatch logic here.
        result = get_simulation().run_day(day, int(count), demand, previous, repeat)
        return result, ""
    except Exception as error:
        return no_update, f"Could not run scenario: {error}. Any previous results remain displayed."


def duration(value):
    if value is None:
        return "—"
    minutes, seconds = divmod(round(value), 60)
    return f"{minutes}:{seconds:02d}"


def rate(group):
    value = group.get("late_rate")
    return "— (no visits)" if value is None else f"{value:.1%} ({group['late']}/{group['visits']})"


@app.callback(Output("display-data", "data"), Output("metrics", "children"),
              Output("comparison", "children"), Output("run-label", "children"),
              Output("repeat", "disabled"), Output("export", "disabled"),
              Input("current-run", "data"), Input("policy", "value"))
def show_report(run, policy):
    if not run:
        return None, [], "Run a scenario to see its comparison.", "Choose settings above to begin.", True, True
    try:
        display = report_for_display(run, policy)
    except Exception as error:
        return None, [], f"Cannot display report: {error}", "No animation substituted.", False, False
    selected = run["reports"][policy]
    metrics, scores = selected["metrics"], selected["scores"]
    cards = [(metrics["visits"], "Dispatched visits"),
             (duration(metrics["median_response"]), "Median response · m:ss"),
             (duration(metrics["longest_response"]), "Longest response · m:ss"),
             (rate(scores["Total"]), "Response failure rate")]
    view = [html.Div([html.Strong(str(value)), html.Span(label)], className="metric") for value, label in cards]
    headers = ["Policy", "Visits", "Waited", "Median m:ss", "Longest m:ss", "Cooking failures", "Other error failures", "Review failures", "Overall failure rate"]
    rows = []
    for name, report in run["reports"].items():
        m, s = report["metrics"], report["scores"]
        cells = [name.replace("_", " ").title(), m["visits"], m["waited"], duration(m["median_response"]),
                 duration(m["longest_response"]), rate(s["Cooking Error"]), rate(s["Other Error"]), rate(s["Review"]), rate(s["Total"])]
        rows.append(html.Tr([html.Td(str(cell)) for cell in cells], className="selected" if name == policy else ""))
    table = html.Table([html.Thead(html.Tr([html.Th(h) for h in headers])), html.Tbody(rows)])
    label = f"{run['day']} / scenario {run['number']} / {run['robot_count']} robot(s) / {run['demand_level']} demand / {run['activity_count']} activities"
    return display, view, table, label, False, False


@app.callback(Output("download", "data"), Input("export", "n_clicks"),
              State("current-run", "data"), prevent_initial_call=True)
def export_report(clicks, run):
    if not run:
        raise PreventUpdate
    return dcc.send_string(json.dumps(run, indent=2), f"smart-care-{run['day']}-run-{run['number']}.json")


app.clientside_callback(
    "function(data) { if (window.SCCNeighborhood) window.SCCNeighborhood.load(data); return ''; }",
    Output("animation-sink", "children"), Input("display-data", "data"))

if __name__ == "__main__":
    app.run(debug=False, port=8051)
