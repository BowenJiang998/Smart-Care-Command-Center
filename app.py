"""Dash dashboard for the 24-hour care robot simulation."""

from datetime import date

import plotly.graph_objects as go
from dash import Dash, Input, Output, State, ctx, dcc, html, no_update
from dash.exceptions import PreventUpdate

from distance import NAMES, Positions, format_time, carerobot_house
from route_map import ROADS, road_path, travel_time
from responseScoring import format_late_rate
from neighborhood_simulation_class import DailySimulation


simulation = DailySimulation()
policies = {
    "first_come": "First come, first served",
    "urgency_first": "Urgency first",
    "closest_first": "Closest first",
    "deadline_first": "Deadline first",
}
locations = [{"label": name, "value": i} for i, name in enumerate(NAMES)]
app = Dash(__name__, title="Smart Care Command Center")

# Keep the dashboard styling in this file so no CSS setup is required.
app.index_string = app.index_string.replace("</head>", """
<style>
*{box-sizing:border-box} body{margin:0;background:#f4f8fc;color:#17324d;font:16px/1.5 Arial,sans-serif}
main{max-width:1120px;margin:auto;padding:24px} h1,h2,h3{line-height:1.2;margin:0 0 14px}
h1{font-size:32px} h2{font-size:22px} h3{font-size:17px}
header{background:#154574;color:white;padding:24px;border-radius:14px}
section{background:white;border:1px solid #d3e0eb;padding:20px;margin:16px 0;border-radius:12px}
.controls{display:flex;align-items:flex-end;gap:14px;flex-wrap:wrap}
.field{flex:1;min-width:175px} label{display:block;font-weight:bold;margin-bottom:5px}
button{border:1px solid #19639f;background:#19639f;color:white;padding:10px 16px;border-radius:7px;
font:inherit;cursor:pointer} button:disabled{opacity:.55;cursor:wait}
button:focus-visible{outline:3px solid #e4a22c} .scroll{overflow:auto}
table{border-collapse:collapse;width:100%;font-size:14px} th,td{text-align:left;padding:8px;
border-bottom:1px solid #d7e2eb;white-space:nowrap} th{background:#eef5fb}
p{margin:9px 0} .notice{color:#984015} .after{margin-top:12px}
header p{margin:6px 0 0;opacity:.85} .scroll{max-height:440px}
th{position:sticky;top:0;z-index:1} tbody tr:hover{background:#f6f9fc}
.badge{display:inline-block;padding:2px 10px;border-radius:999px;font-size:13px;font-weight:bold}
.Error{background:#fde3df;color:#a42a1c} .Review{background:#fdf0d5;color:#8a5a00}
.Normal{background:#e0f3e6;color:#1d6b38} .Unknown{background:#eceff2;color:#56636f}
.muted{color:#8a99a8}
.cards{display:flex;gap:12px;flex-wrap:wrap;margin-top:14px}
.card{flex:1;min-width:150px;background:#f6f9fc;border:1px solid #d7e2eb;border-radius:10px;padding:12px 14px}
.card strong{display:block;font-size:24px} .card span{font-size:13px;color:#56636f}
</style></head>""")


def field(label, component):
    return html.Div([html.Label(label, htmlFor=component.id), component], className="field")


def table(headers, rows):
    return html.Div(html.Table([
        html.Thead(html.Tr([html.Th(label) for label in headers])),
        html.Tbody([html.Tr([html.Td(value) for value in row]) for row in rows]),
    ]), className="scroll")


def badge(result):
    """Coloured label for a detector result (Error, Review, Normal or Unknown)."""
    return html.Span(result, className=f"badge {result}")


def display_duration(seconds):
    return format_time(round(seconds)) if seconds is not None else "—"


def clock(seconds):
    day, seconds = divmod(round(seconds), 86400)
    hour, seconds = divmod(seconds, 3600)
    minute, second = divmod(seconds, 60)
    time = f"{hour:02d}:{minute:02d}:{second:02d}"
    return time if day == 0 else f"Day {day + 1} {time}"


def layout():
    return html.Main([
        html.Header([html.H1("Smart Care Command Center"),
                     html.P("Simulated care robot dispatch for 44 resident buildings")]),
        dcc.Store(id="current-run"),  # One tab's current reports and per-date run counts.
        html.Section([
            html.H2("24-hour simulation"),
            html.Div([
                field("Simulation date", dcc.DatePickerSingle(
                    id="day", date=date.today(), display_format="YYYY-MM-DD",
                    min_date_allowed=date(1900, 1, 1), max_date_allowed=date(2100, 12, 31))),
                field("Care robots", dcc.Input(id="fleet", type="number", value=1, min=1, step=1)),
                field("Demand level", dcc.Dropdown(
                    id="demand-level",
                    options=[
                        {"label": "Normal (24 hours)", "value": "normal"},
                        {"label": "High (8 hours)", "value": "high"},
                        {"label": "Peak (4 hours)", "value": "peak"},
                    ],
                    value="normal",
                    clearable=False
                )),
                field("Dispatch policy", dcc.Dropdown(id="policy", options=policies,
                                                      value="first_come", clearable=False)),
                html.Button("Run selected day", id="run-day"),
            ], className="controls"),
            html.P(id="message", role="status", className="notice"),
        ]),
        html.Div([
            html.Section([
                html.H2(id="run-heading"),
                html.Div(id="summary-cards", className="cards"),
                html.P("Repeat this day for a new scenario, or choose another date above and click Run selected day."),
                html.Button("Repeat this day", id="repeat-day"),
            ]),
            html.Section([html.H2("Policy comparison"), html.Div(id="comparison")]),
            html.Section([
                html.H2(id="route-heading"),
                html.Div([
                    field("Robot", dcc.Dropdown(id="robot", clearable=False)),
                ], className="controls"),
                dcc.Store(id="robot-trips"),
                html.Div([
                    field("Trip", dcc.Dropdown(id="trip", clearable=False)),
                    html.Button("Previous", id="prev-trip"),
                    html.Button("Next", id="next-trip"),
                ], id="trip-controls", className="controls after"),
                html.Div(id="trip-summary", role="status", className="after"),
                dcc.Graph(id="map", config={"displayModeBar": False, "scrollZoom": False}),
                html.Details([html.Summary("Full itinerary"), html.Div(id="itinerary")]),
            ]),
            html.Section([html.H2("All visits in dispatch order"), html.Div(id="queue")]),
            html.Section([
                html.H2("Building details"),
                field("Resident building", dcc.Dropdown(id="building", options=locations[1:],
                                                        value=1, clearable=False)),
                html.Div(id="detail", className="after"),
            ]),
        ], id="results", hidden=True),
        html.Section([
            html.H2("Travel time lookup"),
            html.Div([
                field("From", dcc.Dropdown(id="origin", options=locations, value=0, clearable=False)),
                field("To", dcc.Dropdown(id="destination", options=locations, value=1, clearable=False)),
            ], className="controls"),
            html.P(id="travel-time"),
        ]),
    ])


app.layout = layout


@app.callback(
    Output("current-run", "data"), Output("message", "children"),
    Input("run-day", "n_clicks"), Input("repeat-day", "n_clicks"),
    State("day", "date"), State("fleet", "value"),
    State("demand-level", "value"),
    State("current-run", "data"),
    prevent_initial_call=True,
    running=[(Output("run-day", "disabled"), True, False),
             (Output("repeat-day", "disabled"), True, False)],
)
def start_run(run_clicks, repeat_clicks, chosen_day, robot_count, demand_level, previous):
    repeat = ctx.triggered_id == "repeat-day"
    if repeat and not previous:
        raise PreventUpdate
    if not repeat and (not isinstance(robot_count, int) or robot_count < 1):
        return no_update, "Enter a whole number of care robots (1 or more)."
    if (
        not repeat and previous
        and chosen_day == previous["day"]
        and robot_count == previous["robot_count"]
        and demand_level == previous.get("demand_level", "normal")
    ):
        return no_update, "Use Repeat this day for another run of the displayed date."

    try:
        # Pass the control values to the simulation and display the returned report.
        report = simulation.run_day(chosen_day, robot_count, demand_level, previous, repeat)
        return report, ""
    except (TypeError, ValueError) as error:
        return no_update, f"Could not run the simulation. {error}"


@app.callback(
    Output("results", "hidden"), Output("run-heading", "children"),
    Output("comparison", "children"), Output("robot", "options"), Output("robot", "value"),
    Input("current-run", "data"),
)
def show_run(run):
    if not run:
        return True, "", [], [], None

    rows = []
    for policy, report in run["reports"].items():
        metrics = report["metrics"]
        scores = report["scores"]
        rows.append([policies[policy], metrics["visits"], metrics["waited"],
                     display_duration(metrics["median_response"]),
                     display_duration(metrics["longest_response"]),
                     display_duration(metrics["travel_seconds"]),
                     format_late_rate(scores["Cooking Error"]), format_late_rate(scores["Other Error"]),
                     format_late_rate(scores["Review"]), format_late_rate(scores["Total"])])
    comparison = table(["Policy", "Visits", "Waited for a robot", "Median response", "Longest response", "Total travel",
                        "Late cooking errors", "Late other errors", "Late reviews", "All late"], rows)
    robots = [{"label": f"Robot {i}", "value": i} for i in range(1, run["robot_count"] + 1)]
    heading = f"{run['day']} · Run {run['number']} · {run['robot_count']} robot(s) · {run['activity_count']} activities"
    return False, heading, comparison, robots, 1


def route_figure(visit):
    """Draw the road network and the selected trip along its shortest road route."""
    fig = go.Figure()

    # Every road in the NetworkX graph, drawn as a thin grey line.
    for a, b in ROADS.edges():
        fig.add_scatter(x=[Positions[a][0], Positions[b][0]], y=[Positions[a][1], Positions[b][1]],
                        mode="lines", line=dict(color="#dde5ec", width=1),
                        hoverinfo="skip", showlegend=False)

    # Every location as a grey dot.
    fig.add_scatter(x=[x for x, y in Positions], y=[y for x, y in Positions],
                    mode="markers", marker=dict(size=7, color="#c4cfd7"), text=NAMES,
                    hovertemplate="%{text}<extra></extra>", showlegend=False)

    def location(number, label, symbol, color):
        x, y = Positions[number]
        fig.add_scatter(x=[x], y=[y], mode="markers", name=label, text=[NAMES[number]],
                        marker=dict(symbol=symbol, size=14, color=color, line=dict(width=1, color="white")),
                        hovertemplate=label + " · %{text}<extra></extra>")

    location(carerobot_house, "Base", "square", "#68788a")

    if visit:
        origin, destination = visit["from_building"], visit["building"]
        path = road_path(origin, destination)  # NetworkX shortest route
        if len(path) > 1:
            # The road the robot walks, through every building on the way.
            fig.add_scatter(x=[Positions[n][0] for n in path], y=[Positions[n][1] for n in path],
                            mode="lines", line=dict(color="#205984", width=3),
                            name="Route", hoverinfo="skip")
            # An arrowhead on the last part of the route shows the direction.
            (x0, y0), (x1, y1) = Positions[path[-2]], Positions[path[-1]]
            fig.add_annotation(x=x1, y=y1, ax=x0, ay=y0, xref="x", yref="y", axref="x", ayref="y",
                               text="", showarrow=True, arrowhead=3, arrowsize=1.2, arrowwidth=2.5,
                               arrowcolor="#205984", standoff=7)
            location(origin, "Departure", "circle", "#16658a")
            location(destination, "Arrival", "diamond", "#b2540e")
        else:
            location(origin, "Same building", "diamond", "#b2540e")

    fig.update_layout(height=410, margin=dict(t=8, b=5, l=12, r=12), plot_bgcolor="#f6f9fc",
                      legend=dict(orientation="h", x=0.5, xanchor="center", y=-0.02),
                      xaxis=dict(visible=False, range=[-540, 540], fixedrange=True),
                      yaxis=dict(visible=False, range=[-520, 520], fixedrange=True,
                                 scaleanchor="x", scaleratio=1))
    return fig


@app.callback(Output("robot-trips", "data"), Output("itinerary", "children"), Output("route-heading", "children"),
              Input("current-run", "data"), Input("policy", "value"), Input("robot", "value"))
def show_route(run, policy, robot):
    if not run or robot is None:
        raise PreventUpdate
    report = run["reports"][policy]
    trips = []
    for event_id in report["order"]:
        visit = report["activities"][event_id]
        if visit["carerobot_number"] == robot:
            trips.append(visit)

    rows = [[i, NAMES[v["from_building"]], NAMES[v["building"]],
             clock(v["dispatch_seconds"]), clock(v["arrival_seconds"]), format_time(round(v["travel_seconds"]))]
            for i, v in enumerate(trips, 1)]
    itinerary = table(["Stop", "From", "To", "Depart", "Arrive", "Travel"], rows) if rows else "No visits."
    return trips, itinerary, f"Robot {robot} route · {policies[policy]}"


@app.callback(Output("trip", "options"), Output("trip", "value"),
              Input("robot-trips", "data"), Input("prev-trip", "n_clicks"), Input("next-trip", "n_clicks"),
              State("trip", "value"))
def select_trip(trips, prev_clicks, next_clicks, current):
    if not trips:
        return [], None
    # Reset to stop 1 when the user changes the robot, policy, or simulation run.
    if ctx.triggered_id in ("prev-trip", "next-trip"):
        change = 1 if ctx.triggered_id == "next-trip" else -1
        return no_update, max(1, min(len(trips), (current or 1) + change))
    options = [{"label": f"Stop {i} · {NAMES[v['building']]} · {clock(v['arrival_seconds'])}", "value": i}
               for i, v in enumerate(trips, 1)]
    return options, 1


@app.callback(Output("map", "figure"), Output("trip-summary", "children"),
              Output("prev-trip", "disabled"), Output("next-trip", "disabled"), Output("trip", "disabled"),
              Input("robot-trips", "data"), Input("trip", "value"))
def draw_trip(trips, stop):
    if not trips:
        return route_figure(None), "This robot stayed at the base.", True, True, True
    stop = min(max(stop or 1, 1), len(trips))
    v = trips[stop - 1]
    origin, destination = v["from_building"], v["building"]
    if origin == destination:
        leg = f"Stayed at {NAMES[destination]}"
    else:
        leg = f"{NAMES[origin]} → {NAMES[destination]}"
    summary = [html.Strong(f"Stop {stop} of {len(trips)} · {leg}"),
               html.Div([f"{v['activity']} ", badge(v["result"]), f" · Depart {clock(v['dispatch_seconds'])}"
                         f" · Arrive {clock(v['arrival_seconds'])} · Travel {format_time(round(v['travel_seconds']))}"])]
    return route_figure(v), summary, stop == 1, stop == len(trips), False


@app.callback(Output("summary-cards", "children"), Input("current-run", "data"), Input("policy", "value"))
def show_summary(run, policy):
    """Four headline numbers for the policy chosen in the Dispatch policy dropdown."""
    if not run:
        raise PreventUpdate
    report = run["reports"][policy]
    metrics, total = report["metrics"], report["scores"]["Total"]
    cards = [
        (metrics["visits"], "Robot visits"),
        (metrics["waited"], "Waited for a robot"),
        (display_duration(metrics["median_response"]), "Median response"),
        (format_late_rate(total), "Late visits"),
    ]
    return [html.Div([html.Strong(value), html.Span(label)], className="card") for value, label in cards]


@app.callback(Output("queue", "children"), Input("current-run", "data"), Input("policy", "value"))
def show_queue(run, policy):
    if not run:
        raise PreventUpdate
    report = run["reports"][policy]
    rows = []
    for i, event_id in enumerate(report["order"], 1):
        v = report["activities"][event_id]
        rows.append([i, NAMES[v["building"]], v["activity"], badge(v["result"]), v["priority"],
                     v["carerobot_number"], clock(v["alert_seconds"]), clock(v["decision_seconds"]),
                     clock(v["arrival_seconds"]), format_time(round(v["response_seconds"]))])
    return table(["#", "Building", "Activity", "Result", "Priority", "Robot", "Alert", "Decision",
                  "Arrival", "Response"], rows) if rows else "No visits were required."


@app.callback(Output("detail", "children"), Input("current-run", "data"),
              Input("policy", "value"), Input("building", "value"))
def show_building(run, policy, building):
    if not run or building is None:
        raise PreventUpdate
    activities = run["reports"][policy]["activities"].values()
    records = sorted((item for item in activities if item["building"] == building),
                     key=lambda item: item["start_seconds"])
    # Show only the schedule and robot response. Recording files and sensor events stay hidden.
    rows = []
    for record in records:
        if "carerobot_number" in record:
            robot = f"Robot {record['carerobot_number']}"
            alert = clock(record["alert_seconds"])
            arrival = clock(record["arrival_seconds"])
        else:
            robot, alert, arrival = html.Span("No alert", className="muted"), "", ""
        rows.append([clock(record["start_seconds"]), record["activity"], badge(record["result"]),
                     robot, alert, arrival])
    return [html.P(f"{len(records)} scheduled activities"),
            table(["Start", "Activity", "Result", "Robot", "Alert", "Arrival"], rows)]


@app.callback(Output("travel-time", "children"), Input("origin", "value"), Input("destination", "value"))
def lookup(origin, destination):
    if origin is None or destination is None:
        return "Choose both locations."
    route = " → ".join(NAMES[n] for n in road_path(origin, destination))
    return f"{format_time(travel_time(origin, destination))} (min:sec) · Route: {route}"


if __name__ == "__main__":
    app.run()
