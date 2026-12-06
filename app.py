"""Dash dashboard for the 24-hour care robot simulation."""

from collections import defaultdict
from datetime import date
import math
import random
from statistics import median


import networkx as nx
import plotly.graph_objects as go
from dash import Dash, Input, Output, State, ctx, dcc, html, no_update
from dash.exceptions import PreventUpdate

from carerobot_class import Carerobot
from policy import POLICY_KEYS
from Dataloader import load_events
from distance import NAMES, Positions, format_time, carerobot_house, travel_time
from detector import detect_recording
from responseScoring import format_late_rate, score_report
from peakdemand import apply_demand


events = load_events()

def recording_catalog(sensor_events):
    # Detect each recording once. The assigned house and time change on each run.
    catalog = {}
    participants = defaultdict(dict)
    for name, rows in sensor_events.groupby("source_file"):
        participant, task, extension = name.rsplit(".", 2)
        if extension != "csv" or task not in {"t1", "t2", "t3", "t4", "t5"}:
            raise ValueError(f"Unexpected recording filename: {name}")
        start = rows["timestamp"].min()
        duration = (rows["timestamp"].max() - start).total_seconds()
        result = detect_recording(rows)
        alert_time = result.pop("alert_time")
        if result["result"] in ("Error", "Review"):
            result["alert_offset"] = (alert_time - start).total_seconds()
        result["latest_start"] = 86399 - math.ceil(duration)
        if result["latest_start"] < 0:
            raise ValueError(f"{name} is too long for a 24-hour day.")
        catalog[name] = result
        participants[participant][task] = name
    return catalog, participants


catalog, participants = recording_catalog(events)
policies = {"first_come": "First come, first served", "urgency_first": "Urgency first"}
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
</style></head>""")


def field(label, component):
    return html.Div([html.Label(label, htmlFor=component.id), component], className="field")


def table(headers, rows):
    return html.Div(html.Table([
        html.Thead(html.Tr([html.Th(label) for label in headers])),
        html.Tbody([html.Tr([html.Td(value) for value in row]) for row in rows]),
    ]), className="scroll")


def clock(seconds):
    day, seconds = divmod(round(seconds), 86400)
    hour, seconds = divmod(seconds, 3600)
    minute, second = divmod(seconds, 60)
    time = f"{hour:02d}:{minute:02d}:{second:02d}"
    return time if day == 0 else f"Day {day + 1} {time}"


def layout():
    return html.Main([
        html.Header(html.H1("Smart Care Command Center")),
        dcc.Store(id="current-run"),  # One tab's current reports and per-date run counts.
        html.Section([
            html.H2("24-hour simulation"),
            html.Div([
                field("Simulation date", dcc.DatePickerSingle(
                    id="day", date=date.today(), display_format="YYYY-MM-DD",
                    min_date_allowed=date(1900, 1, 1), max_date_allowed=date(2100, 12, 31))),
                field("Care robots", dcc.Dropdown(id="fleet", options=[1, 2, 3], value=1, clearable=False)),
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
                html.P("Repeat this day for a new scenario, or choose another date above and click Run selected day."),
                html.Button("Repeat this day", id="repeat-day"),
            ]),
            html.Section([html.H2("Policy comparison"), html.Div(id="comparison")]),
            html.Section([
                html.H2(id="route-heading"),
                html.Div([
                    field("Robot", dcc.Dropdown(id="robot", clearable=False)),
                ], className="controls"),
                dcc.Graph(id="map", config={"displaylogo": False, "scrollZoom": False}),
                html.Div(id="itinerary"),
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


def schedule_day(seed):
    """Give each house one participant and a random number of daily activities."""
    rng = random.Random(seed)
    houses = len(NAMES) - 1
    complete = sorted(person for person, tasks in participants.items() if len(tasks) == 5)
    if len(complete) < houses:
        raise ValueError(f"Need {houses} participants with five distinct tasks each.")
    residents = rng.sample(complete, houses)

    activities = {}
    for building, resident in enumerate(residents, start=1):
        recordings = sorted(participants[resident].values())
        activity_count = rng.randint(3, 10)
        for occurrence in range(1, activity_count + 1):
            # A resident can repeat a task. Give every occurrence its own ID
            # so two uses of the same CSV both appear in the queue and report.
            event_id = f"B{building:02d}-{occurrence:02d}"
            name = rng.choice(recordings)
            activity = catalog[name].copy()
            activity["building"] = building
            activity["start_seconds"] = rng.randint(0, activity.pop("latest_start"))
            if "alert_offset" in activity:
                activity["alert_seconds"] = activity["start_seconds"] + activity.pop("alert_offset")
            activities[event_id] = activity
    return activities


def dispatch_day(schedule, carerobot_count, policy):
    """Serve alerts in time order or urgency order with an independent fleet."""
    activities = {event_id: activity.copy() for event_id, activity in schedule.items()}
    fleet = [Carerobot() for _ in range(carerobot_count)]
    pending = [event_id for event_id, activity in activities.items() if "alert_seconds" in activity]
    order = []

    # The team's urgency rule looks up the result by building. Give it the
    # specific activity being ranked, including when two alerts share a house.
    def rank(event_id):
        activity = activities[event_id]
        building = activity["building"]
        return POLICY_KEYS[policy](activity, {building: activity}), event_id

    while pending:
        index = min(range(len(fleet)), key=lambda i: fleet[i].getAvailableSeconds())
        robot = fleet[index]
        earliest = min(activities[event_id]["alert_seconds"] for event_id in pending)
        decision = max(earliest, robot.getAvailableSeconds())
        waiting = [event_id for event_id in pending if activities[event_id]["alert_seconds"] <= decision]
        event_id = min(waiting, key=rank)
        pending.remove(event_id)

        visit = activities[event_id]
        visit["decision_seconds"] = decision
        visit["carerobot_number"] = index + 1
        visit["from_building"] = robot.getCurrentBuilding()
        visit.update(robot.respond_to_alert(visit["building"], visit["alert_seconds"]))
        visit["available_seconds"] = robot.getAvailableSeconds()
        order.append(event_id)

    # score_report looks up each entry in visit_order. Use occurrence IDs as
    # its lookup keys so every visit to the same physical house gets scored.
    scores = score_report({"buildings": activities, "visit_order": order})["groups"]
    return {"activities": activities, "order": order, "scores": scores}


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
    if ctx.triggered_id == "repeat-day":
        if not previous:
            raise PreventUpdate
        # Repeat the displayed date and fleet even if the input controls were edited.
        chosen_day = previous["day"]
        robot_count = previous["robot_count"]
    elif (
                previous
                and chosen_day == previous["day"]
                and robot_count == previous["robot_count"]
                and demand_level == previous.get("demand_level", "normal")
        ):
        return no_update, "Use Repeat this day for another run of the displayed date."

    try:
        chosen_day = date.fromisoformat(chosen_day).isoformat()
        counts = dict(previous["counts"]) if previous else {}
        if previous and ctx.triggered_id == "run-day" and chosen_day == previous["day"]:
            # A fleet-size comparison should reuse the displayed scenario.
            run_number = previous["number"]
        else:
            run_number = counts.get(chosen_day, 0) + 1
        seed = f"{chosen_day}-run-{run_number}"

        schedule = schedule_day(seed)
        schedule = apply_demand(schedule, demand_level)
        reports = {
            policy: dispatch_day(schedule, robot_count, policy)
            for policy in policies
        }
    except (TypeError, ValueError) as error:
        return no_update, f"Could not run the simulation. {error}"

    counts[chosen_day] = run_number
    return {
        "day": chosen_day,
        "number": run_number,
        "counts": counts,
        "robot_count": robot_count,
        "demand_level": demand_level,
        "activity_count": len(schedule),
        "reports": reports
    }, ""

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
        visits = [report["activities"][name] for name in report["order"]]
        times = [v["response_seconds"] for v in visits]
        scores = report["scores"]
        rows.append([policies[policy], len(visits),
                     sum(v["decision_seconds"] > v["alert_seconds"] for v in visits),
                     format_time(round(median(times))) if times else "—",
                     format_time(round(max(times))) if times else "—",
                     format_time(round(sum(v["travel_seconds"] for v in visits))),
                     format_late_rate(scores["Cooking Error"]), format_late_rate(scores["Other Error"]),
                     format_late_rate(scores["Review"]), format_late_rate(scores["Total"])])
    comparison = table(["Policy", "Visits", "Waited for a robot", "Median response", "Longest response", "Total travel",
                        "Late cooking errors", "Late other errors", "Late reviews", "All late"], rows)
    robots = [{"label": f"Robot {i}", "value": i} for i in range(1, run["robot_count"] + 1)]
    heading = f"{run['day']} · Run {run['number']} · {run['robot_count']} robot(s) · {run['activity_count']} activities"
    return False, heading, comparison, robots, 1


def route_figure(visits):
    # Use the robot's recorded trips and the coordinates from distance.py.
    graph = nx.MultiDiGraph()
    graph.add_nodes_from(range(len(NAMES)))
    for dest, visit in visits:
        graph.add_edge(visit["from_building"], dest)

    fig = go.Figure()
    for origin, dest in graph.edges():
        x0, y0 = Positions[origin]
        x1, y1 = Positions[dest]
        fig.add_annotation(x=x1, y=y1, ax=x0, ay=y0, xref="x", yref="y", axref="x", ayref="y",
                           text="", showarrow=True, arrowhead=3, arrowsize=1.5, arrowwidth=2,
                           arrowcolor="#26689f", standoff=12)

    fig.add_scatter(x=[Positions[n][0] for n in graph], y=[Positions[n][1] for n in graph],
                    mode="markers", text=NAMES, marker=dict(color="#a9bccd", size=9),
                    hovertemplate="%{text}<extra></extra>")
    x, y = Positions[carerobot_house]
    fig.add_scatter(x=[x], y=[y], mode="markers+text", text=["Base"], textposition="middle left",
                    marker=dict(symbol="square", color="#167759", size=14),
                    hovertemplate="Robot base<extra></extra>")
    if visits:
        stops = defaultdict(list)
        for number, (building, visit) in enumerate(visits, start=1):
            stops[building].append((number, visit))
        fig.add_scatter(
            x=[Positions[b][0] for b in stops], y=[Positions[b][1] for b in stops],
            mode="markers+text", marker=dict(color="#154574", size=27), textfont=dict(color="white"),
            text=[str(items[0][0]) + ("+" if len(items) > 1 else "") for items in stops.values()],
            hovertext=[NAMES[b] + "<br>" + "<br>".join(
                f"Stop {i} · {v['activity']} · {clock(v['arrival_seconds'])}" for i, v in items)
                for b, items in stops.items()], hovertemplate="%{hovertext}<extra></extra>")
    fig.update_layout(height=460, margin=dict(t=10, b=10, l=20, r=20), showlegend=False,
                      xaxis=dict(visible=False, range=[-590, 540]),
                      yaxis=dict(visible=False, range=[-520, 520], scaleanchor="x", scaleratio=1))
    return fig


@app.callback(Output("map", "figure"), Output("itinerary", "children"), Output("route-heading", "children"),
              Input("current-run", "data"), Input("policy", "value"), Input("robot", "value"))
def show_route(run, policy, robot):
    if not run or robot is None:
        raise PreventUpdate
    report = run["reports"][policy]
    visits = []
    for name in report["order"]:
        visit = report["activities"][name]
        if visit["carerobot_number"] == robot:
            visits.append((visit["building"], visit))
    rows = [[i, NAMES[v["from_building"]], NAMES[b], v["recording"], clock(v["dispatch_seconds"]),
             clock(v["arrival_seconds"]), format_time(round(v["travel_seconds"]))]
            for i, (b, v) in enumerate(visits, 1)]
    itinerary = table(["Stop", "From", "To", "Recording", "Depart", "Arrive", "Travel"], rows) if rows else (
        f"Robot {robot} stayed at the base for this run.")
    return route_figure(visits), itinerary, f"Robot {robot} route · {policies[policy]}"


@app.callback(Output("queue", "children"), Input("current-run", "data"), Input("policy", "value"))
def show_queue(run, policy):
    if not run:
        raise PreventUpdate
    report = run["reports"][policy]
    rows = []
    for i, event_id in enumerate(report["order"], 1):
        v = report["activities"][event_id]
        rows.append([i, NAMES[v["building"]], v["recording"], v["activity"], v["result"], v["priority"],
                     v["carerobot_number"], clock(v["alert_seconds"]), clock(v["decision_seconds"]),
                     clock(v["arrival_seconds"]), format_time(round(v["response_seconds"]))])
    return table(["#", "Building", "Recording", "Activity", "Result", "Priority", "Robot", "Alert", "Decision",
                  "Arrival", "Response"], rows) if rows else "No visits were required."


@app.callback(Output("detail", "children"), Input("current-run", "data"),
              Input("policy", "value"), Input("building", "value"))
def show_building(run, policy, building):
    if not run or building is None:
        raise PreventUpdate
    activities = run["reports"][policy]["activities"].values()
    records = sorted((item for item in activities if item["building"] == building),
                     key=lambda item: item["start_seconds"])
    details = [html.P(f"{len(records)} scheduled activities")]
    columns = ["date", "time", "sensor", "message"]
    for record in records:
        name = record["recording"]
        rows = events.loc[events["source_file"] == name].sort_values("timestamp", kind="stable")
        title = f"{clock(record['start_seconds'])} · {name} · {record['activity']} · {record['result']}"
        content = [html.Summary(title)]
        if "carerobot_number" in record:
            content.append(html.P(f"Robot {record['carerobot_number']} · alert {clock(record['alert_seconds'])}"
                                  f" · arrival {clock(record['arrival_seconds'])}"))
        content.extend([html.P(f"{len(rows)} sensor events"),
                        table(columns, rows[columns].itertuples(index=False, name=None))])
        details.append(html.Details(content))
    return details


@app.callback(Output("travel-time", "children"), Input("origin", "value"), Input("destination", "value"))
def lookup(origin, destination):
    if origin is None or destination is None:
        return "Choose both locations."
    return f"{format_time(travel_time(origin, destination))} (min:sec)"


if __name__ == "__main__":
    app.run()
