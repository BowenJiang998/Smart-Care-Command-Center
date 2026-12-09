# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 12/9/2026
# Description: Dash GUI (AI-assisted, GUI only) for the Smart Care 24-hour care robot simulation.
# The user picks a date, robot count and demand level; the team's DailySimulation runs the day and
# this page plays it back, compares the four dispatch policies, and lists every robot visit.
# Run with:  python app.py   then open the address printed in the terminal.

import json
from datetime import date

from dash import Dash, Input, Output, State, ctx, dcc, html, no_update
from dash.exceptions import PreventUpdate

from distance import NAMES, format_time
from frontend_adapter import report_for_display
from gui_style import page_template
from neighborhood_simulation_class import DailySimulation
from playback import alert_phase, clock, next_event, robot_color, scene_figure, snapshot

# The team's simulation; loading it reads every CSV file once when the app starts.
simulation = DailySimulation()

# Display names for the four dispatch policies implemented in policy.py.
POLICIES = {
    "first_come": "First come",
    "urgency_first": "Urgency first",
    "closest_first": "Closest first",
    "deadline_first": "Deadline first",
}

# Playback speeds: simulated seconds that pass per real second.
SPEEDS = [1, 30, 60, 300, 900, 3600]

# The map keeps the same shape as its 920 x 880 canvas and fills the panel's width.
MAP_STYLE = {"width": "100%", "aspectRatio": "920 / 880"}
MAP_CONFIG = {"displayModeBar": False, "scrollZoom": False, "responsive": True}

# Newer Dash versions add a number box beside sliders; hide it where the option exists.
SLIDER_OPTIONS = {"allow_direct_input": False} if "allow_direct_input" in dcc.Slider()._prop_names else {}

# How often (milliseconds) the playback timer ticks while playing.
TICK_MS = 500

# Dropdown options for the resident buildings (location 0 is the robots' base).
BUILDINGS = [{"label": name, "value": index} for index, name in enumerate(NAMES) if index]

app = Dash(__name__, title="Smart Care | Neighborhood")
app.index_string = page_template(app.index_string)


def field(label, component, class_name="field"):
    """A labelled form control."""
    return html.Div([html.Label(label, htmlFor=component.id), component], className=class_name)


def table(headers, rows, selected_row=None):
    """A scrollable HTML table; `selected_row` (an index) is highlighted."""
    body = [html.Tr([html.Td(cell) for cell in row], className="selected" if index == selected_row else "")
            for index, row in enumerate(rows)]
    return html.Div(html.Table([html.Thead(html.Tr([html.Th(h) for h in headers])), html.Tbody(body)]),
                    className="table-scroll")


def badge(result):
    """Coloured label for a detector result (Error, Review, Normal or Unknown)."""
    return html.Span(result, className=f"badge {result}")


def duration(seconds):
    """Format a length of time as m:ss, or a dash when there is no value."""
    if seconds is None:
        return "—"
    minutes, seconds = divmod(round(seconds), 60)
    return f"{minutes}:{seconds:02d}"


def late_rate(group):
    """Format a late-arrival rate as 'percent (late/visits)'."""
    if group.get("late_rate") is None:
        return "— (no visits)"
    return f"{group['late_rate']:.1%} ({group['late']}/{group['visits']})"


app.layout = html.Main([
    html.Header([
        html.Div([html.Div("SMART CARE / SIMULATION LAB", className="eyebrow"),
                  html.H1("Care in motion"),
                  html.P("44 buildings. One shared timeline. Your team's dispatch decisions.")]),
        html.Span("RECORDED SCENARIO PLAYBACK", className="header-tag"),
    ]),

    # Scenario settings.
    html.Section([
        field("Scenario date", dcc.DatePickerSingle(id="day", date=date.today(), display_format="YYYY-MM-DD",
                                                    min_date_allowed=date(1900, 1, 1),
                                                    max_date_allowed=date(2100, 12, 31))),
        field("Care robots", dcc.Input(id="fleet", type="number", value=1, min=1, max=44, step=1),
              "field small"),
        field("Demand", dcc.Dropdown(id="demand", value="normal", clearable=False, options=[
            {"label": "Normal · 24h", "value": "normal"},
            {"label": "High · 8h", "value": "high"},
            {"label": "Peak · 4h", "value": "peak"},
        ])),
        html.Button("Run scenario", id="run", className="primary"),
        html.Button("New scenario, same settings", id="repeat", disabled=True),
    ], className="toolbar"),
    html.P("To compare staffing, change the robot count and run the same date. "
           "New scenario changes the activities.", className="hint"),
    html.Div(id="message", role="status"),
    dcc.Loading(html.Div("Choose settings above to begin.", id="run-label", className="run-label"), type="dot"),

    # Policy choice and playback controls.
    html.Section([
        field("View policy", dcc.Dropdown(id="policy", value="first_come", clearable=False,
                                          options=[{"label": name, "value": key} for key, name in POLICIES.items()])),
        html.Div([
            html.Div([
                html.Button("Play", id="play", disabled=True),
                html.Button("Reset", id="reset", disabled=True),
                html.Button("Next event", id="next-event", disabled=True),
                html.Label("Speed", htmlFor="speed"),
                html.Div(dcc.Dropdown(id="speed", value=300, clearable=False, searchable=False,
                                      options=[{"label": f"{n}×", "value": n} for n in SPEEDS]),
                         className="speed-field"),
                html.Span(id="time-readout"),
            ], className="playback-buttons"),
            html.Div(dcc.Slider(id="seek", min=0, max=86400, step=1, value=0, marks=None,
                                updatemode="drag", **SLIDER_OPTIONS), className="seek"),
        ], className="playback"),
    ], className="toolbar"),

    html.Div(id="metrics", className="metrics"),

    # Map and the live alert list beside it.
    html.Div([
        html.Section([
            html.Div([html.H2("Neighborhood playback"), html.Span(id="playback-clock")], className="section-title"),
            html.Div(dcc.Graph(id="scene", figure=scene_figure(None, 0), style=MAP_STYLE, config=MAP_CONFIG), className="scene"),
            html.P("P1 highest · P2 high · P3 medium. Coloured lines show active trips. "
                   "Click a building for its activities.", className="hint"),
            html.P("Motion follows the team's road paths. Position between supplied departure and arrival "
                   "times is visual interpolation; it does not model traffic or collisions.", className="hint"),
        ], className="map-panel"),
        html.Aside([
            html.H2("At this playback time"),
            html.Div(id="queue-summary"),
            html.Div(html.P("Run a scenario to see alerts here.", className="empty"),
                     id="playback-queue", className="queue"),
        ], className="queue-panel"),
    ], className="stage"),

    html.Section([html.H2("Fleet status"), html.Div(id="fleet-status", className="fleet-status")]),

    html.Section([
        html.H2("Building inspector"),
        field("Building", dcc.Dropdown(id="building", options=BUILDINGS, placeholder="Click a building on the map")),
        html.Div("Click any numbered building on the map.", id="building-inspector", className="after"),
    ]),

    html.Section([
        html.Div([html.H2("Completed-run policy comparison"),
                  html.Button("Download displayed run", id="export", disabled=True)], className="section-title"),
        html.P("These are final results for the complete run, not counters for the playback time. "
               "Failure rate means late arrivals / dispatched visits.", className="hint"),
        html.Div("Run a scenario to see its comparison.", id="comparison"),
    ]),

    # Every robot visit of the run, in dispatch order.
    html.Div([
        html.Section([html.H2("All visits in dispatch order"), html.Div(id="visit-table")]),
    ], id="results", hidden=True),

    html.Details([
        html.Summary("Model scope and data sources"),
        html.P("The team's DailySimulation supplies schedules, assignments, priorities and timings. "
               "The team's scoring supplies arrival targets and late rates. This page only presents those results."),
        html.P("The model uses a circular road network with four shortcuts across the middle. "
               "It does not implement routine rounds or timed escalation. Unknown activities do not create dispatches."),
    ]),

    dcc.Store(id="current-run"),     # The finished run: one report per policy.
    dcc.Store(id="display-data"),    # The selected policy's report, ready for playback.
    dcc.Interval(id="tick", interval=TICK_MS, disabled=True),  # Playback timer.
    dcc.Download(id="download"),
])


# ---------------------------------------------------------------- running a scenario

@app.callback(Output("current-run", "data"), Output("message", "children"),
              Input("run", "n_clicks"), Input("repeat", "n_clicks"),
              State("day", "date"), State("fleet", "value"), State("demand", "value"),
              State("current-run", "data"), prevent_initial_call=True,
              running=[(Output("run", "disabled"), True, False)])
def run_scenario(run_clicks, repeat_clicks, day, count, demand, previous):
    """Run the team's simulation for the chosen settings, or a new scenario with the same settings."""
    repeat = ctx.triggered_id == "repeat"
    if repeat and not previous:
        raise PreventUpdate
    if not repeat and (not isinstance(count, (int, float)) or count != int(count) or not 1 <= count <= 44):
        return no_update, "Choose a whole number of robots from 1 to 44."
    if not day:
        return no_update, "Choose a scenario date."
    try:
        return simulation.run_day(day, int(count), demand, previous, repeat), ""
    except (TypeError, ValueError) as error:
        return no_update, f"Could not run scenario: {error}. Any previous results remain displayed."


@app.callback(Output("display-data", "data"), Output("metrics", "children"), Output("comparison", "children"),
              Output("run-label", "children"), Output("repeat", "disabled"), Output("export", "disabled"),
              Output("seek", "max"), Output("play", "disabled"), Output("reset", "disabled"),
              Output("next-event", "disabled"), Output("results", "hidden"),
              Input("current-run", "data"), Input("policy", "value"))
def show_report(run, policy):
    """Show the headline numbers and policy comparison, and prepare the chosen policy for playback."""
    if not run:
        raise PreventUpdate
    display = report_for_display(run, policy)
    selected = run["reports"][policy]
    metrics, scores = selected["metrics"], selected["scores"]

    cards = [(metrics["visits"], "Dispatched visits"),
             (duration(metrics["median_response"]), "Median response · m:ss"),
             (duration(metrics["longest_response"]), "Longest response · m:ss"),
             (late_rate(scores["Total"]), "Response failure rate")]
    metric_cards = [html.Div([html.Strong(str(value)), html.Span(label)], className="metric")
                    for value, label in cards]

    rows = []
    for name, report in run["reports"].items():
        m, s = report["metrics"], report["scores"]
        rows.append([name.replace("_", " ").title(), m["visits"], m["waited"], duration(m["median_response"]),
                     duration(m["longest_response"]), late_rate(s["Cooking Error"]), late_rate(s["Other Error"]),
                     late_rate(s["Review"]), late_rate(s["Total"])])
    comparison = table(["Policy", "Visits", "Waited", "Median m:ss", "Longest m:ss", "Cooking failures",
                        "Other error failures", "Review failures", "Overall failure rate"],
                       rows, selected_row=list(run["reports"]).index(policy))

    label = (f"{run['day']} / scenario {run['number']} / {run['robot_count']} robot(s) / "
             f"{run['demand_level']} demand / {run['activity_count']} activities")
    return (display, metric_cards, comparison, label, False, False, int(display["end"]) + 1,
            False, False, False, False)


@app.callback(Output("download", "data"), Input("export", "n_clicks"),
              State("current-run", "data"), prevent_initial_call=True)
def export_report(clicks, run):
    """Download the displayed run as a JSON file."""
    if not run:
        raise PreventUpdate
    return dcc.send_string(json.dumps(run, indent=2), f"smart-care-{run['day']}-run-{run['number']}.json")


# ---------------------------------------------------------------- playback controls
# Each control has its own callback so that a timer tick in progress never cancels a click.

@app.callback(Output("seek", "value"), Output("tick", "disabled"), Output("play", "children"),
              Input("display-data", "data"))
def reset_on_new_report(display):
    """A new run or policy starts paused at midnight."""
    return 0, True, "Play"


@app.callback(Output("seek", "value", allow_duplicate=True), Output("tick", "disabled", allow_duplicate=True),
              Output("play", "children", allow_duplicate=True),
              Input("play", "n_clicks"), State("tick", "disabled"), State("seek", "value"), State("seek", "max"),
              prevent_initial_call=True)
def play_pause(clicks, paused, seconds, end):
    """Start or pause playback. Pressing Play at the end starts the day again."""
    if paused and (seconds or 0) >= end:
        seconds = 0
    return seconds, not paused, "Pause" if paused else "Play"


@app.callback(Output("seek", "value", allow_duplicate=True), Output("tick", "disabled", allow_duplicate=True),
              Output("play", "children", allow_duplicate=True),
              Input("reset", "n_clicks"), prevent_initial_call=True)
def reset_playback(clicks):
    """Stop and go back to midnight."""
    return 0, True, "Play"


@app.callback(Output("seek", "value", allow_duplicate=True), Output("tick", "disabled", allow_duplicate=True),
              Output("play", "children", allow_duplicate=True),
              Input("next-event", "n_clicks"), State("seek", "value"), State("display-data", "data"),
              prevent_initial_call=True)
def jump_to_next_event(clicks, seconds, display):
    """Pause and jump to the next alert, departure, arrival or robot becoming free."""
    if not display:
        raise PreventUpdate
    return next_event(display, seconds or 0), True, "Play"


@app.callback(Output("seek", "value", allow_duplicate=True), Output("tick", "disabled", allow_duplicate=True),
              Output("play", "children", allow_duplicate=True),
              Input("tick", "n_intervals"), State("seek", "value"), State("seek", "max"), State("speed", "value"),
              prevent_initial_call=True)
def advance(ticks, seconds, end, speed):
    """Move the playback clock forward on each timer tick and stop at the end."""
    seconds = min((seconds or 0) + speed * TICK_MS / 1000, end)
    if seconds >= end:
        return seconds, True, "Play"
    return seconds, no_update, no_update


@app.callback(Output("building", "value"), Input("scene", "clickData"), prevent_initial_call=True)
def pick_building(click):
    """Clicking a house on the map opens it in the building inspector."""
    location = click["points"][0].get("customdata") if click else None
    if location in (None, 0):
        raise PreventUpdate
    return location


# ---------------------------------------------------------------- drawing one playback moment

def alert_card(item, seconds):
    """A card in the 'At this playback time' list."""
    activity, trip, phase = item["activity"], item["trip"], item["phase"]
    if phase == "Waiting":
        description = "Waiting " + clock(seconds - activity["alert_seconds"])
    elif phase == "Preparing":
        description = "Departing in " + clock(trip["depart"] - seconds)
    elif phase == "En route":
        description = "Arrival in " + clock(trip["arrive"] - seconds)
    else:
        description = "Assistance ends in " + clock(trip["available"] - seconds)
    if trip:
        description += f" · Robot {trip['robot']}"
    priority = activity.get("priority") or "—"
    return html.Article([
        html.Div([html.B(priority, className=f"priority {priority}"), html.Span(phase)]),
        html.Strong(NAMES[activity["building"]]),
        html.P(f"{activity['activity']} · {activity['result']}"),
        html.P(description),
    ], className="alert-card")


def robot_card(robot, status, seconds):
    """A card in the Fleet status section."""
    trip, mode = status["trip"], status["mode"]
    if mode == "Traveling":
        where = f"{NAMES[trip['origin']]} → {NAMES[trip['destination']]}"
    else:
        where = NAMES[status["location"]]
    finish = {"Preparing": "depart", "Traveling": "arrive", "Assisting": "available"}.get(mode)
    remaining = f"{clock(trip[finish] - seconds)} remaining" if finish else "Ready for next supplied assignment"
    return html.Article([html.Strong(f"Robot {robot}"), html.Span(mode, className="robot-mode"),
                         html.P(where), html.Small(remaining)],
                        className="robot-card", style={"borderTopColor": robot_color(robot)})


def inspector(display, building, seconds, trip_by_id):
    """Activities of one building with their playback phase at the current time."""
    if building is None:
        return "Click any numbered building on the map."
    if not display:
        return "Run a scenario to see this building's activities."
    activities = sorted(((event_id, activity) for event_id, activity in display["activities"].items()
                         if activity["building"] == building), key=lambda pair: pair[1]["start_seconds"])
    rows = []
    for event_id, activity in activities:
        trip = trip_by_id.get(event_id)
        if seconds < activity["start_seconds"]:
            phase = "Not started"
        else:
            phase = alert_phase(activity, trip, seconds) or "No alert triggered yet"
        rows.append([clock(activity["start_seconds"]), activity["activity"], badge(activity["result"]), phase,
                     f"Robot {trip['robot']}" if trip else "—", clock(trip["arrive"]) if trip else "—"])
    return [html.H3(NAMES[building]),
            html.P("Activity/result columns describe the completed scenario; "
                   "playback phase reflects the current clock.", className="hint"),
            table(["Start", "Activity", "Final detector result", "Playback phase", "Assigned robot",
                   "Scheduled arrival"], rows) if rows else html.P("No scheduled activities here.", className="empty")]


@app.callback(Output("scene", "figure"), Output("playback-clock", "children"), Output("time-readout", "children"),
              Output("queue-summary", "children"), Output("playback-queue", "children"),
              Output("fleet-status", "children"), Output("building-inspector", "children"),
              Input("seek", "value"), Input("display-data", "data"), Input("building", "value"),
              State("tick", "disabled"))
def draw_moment(seconds, display, building, paused):
    """Redraw the map, alert list, fleet cards and inspector for the current playback time."""
    seconds = seconds or 0
    if not display:
        return (scene_figure(None, 0, building), "", "", "", no_update, "",
                inspector(None, building, 0, {}))
    state = snapshot(display, seconds)

    waiting, active = state["waiting"], state["active"]
    summary = f"{len(waiting)} waiting · {len(active)} active · {state['completed']} completed"
    queue = [html.P("Listed by alert time, not a new dispatch ranking.", className="hint"), html.H3("Waiting")]
    queue += [alert_card(item, seconds) for item in waiting[:30]] or [html.P("No waiting alerts.", className="empty")]
    if len(waiting) > 30:
        queue.append(html.P(f"Showing 30 of {len(waiting)} waiting alerts.", className="hint"))
    queue.append(html.H3("In progress"))
    queue += [alert_card(item, seconds) for item in active] or [html.P("No active responses.", className="empty")]

    fleet = [robot_card(robot, status, seconds) for robot, status in state["robots"].items()]
    return (scene_figure(display, seconds, building, walking=not paused), clock(seconds),
            f"{clock(seconds)} / {clock(display['end'])}", summary, queue, fleet,
            inspector(display, building, seconds, state["trip_by_id"]))


# ---------------------------------------------------------------- visit list

@app.callback(Output("visit-table", "children"), Input("current-run", "data"), Input("policy", "value"))
def show_visits(run, policy):
    """Every robot visit under the chosen policy, in the order robots were assigned."""
    if not run:
        raise PreventUpdate
    report = run["reports"][policy]
    rows = []
    for i, event_id in enumerate(report["order"], 1):
        v = report["activities"][event_id]
        rows.append([i, NAMES[v["building"]], v["activity"], badge(v["result"]), v["priority"],
                     v["carerobot_number"], clock(v["alert_seconds"]), clock(v["decision_seconds"]),
                     clock(v["arrival_seconds"]), format_time(round(v["response_seconds"]))])
    if not rows:
        return "No visits were required."
    return table(["#", "Building", "Activity", "Result", "Priority", "Robot", "Alert", "Decision",
                  "Arrival", "Response"], rows)


if __name__ == "__main__":
    app.run()
