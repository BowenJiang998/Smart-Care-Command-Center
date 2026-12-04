# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 12/3/2026
# Description: Dash front end for running and comparing Smart Care dispatch policies.

from statistics import median

from dash import Dash, Input, Output, State, dcc, html

from Dataloader import load_events
from distance import NAMES, format_time, travel_time
from neighborhood_simulation_class import Simulation


# ---------------------------------------------------------
# LOAD DATA ONCE
# ---------------------------------------------------------

events = load_events()

location_options = [
    {"label": name, "value": index}
    for index, name in enumerate(NAMES)
]

resident_options = location_options[1:]

POLICY_LABELS = {
    "first_come": "Policy A · First come, first served",
    "urgency_first": "Policy B · Urgency first",
}


# ---------------------------------------------------------
# SMALL DISPLAY HELPERS
# ---------------------------------------------------------

def display_time(seconds):
    """Show simulation seconds as min:sec."""
    if seconds is None:
        return "—"
    return format_time(round(seconds))


def status_class(result):
    if result == "Error":
        return "status status-error"
    if result == "Review":
        return "status status-review"
    if result == "Normal":
        return "status status-normal"
    return "status status-unknown"


def build_metrics(report):
    buildings = report["buildings"]
    visits = [buildings[number] for number in report["visit_order"]]

    errors = sum(result["result"] == "Error" for result in buildings.values())
    reviews = sum(result["result"] == "Review" for result in buildings.values())

    response_times = [visit["response_seconds"] for visit in visits]
    travel_times = [visit["travel_seconds"] for visit in visits]

    return {
        "visits": len(visits),
        "errors": errors,
        "reviews": reviews,
        "median_response": median(response_times) if response_times else None,
        "longest_response": max(response_times) if response_times else None,
        "total_travel": sum(travel_times),
    }


def metric_card(label, value, note=None):
    children = [
        html.Div(label, className="metric-label"),
        html.Div(value, className="metric-value"),
    ]
    if note:
        children.append(html.Div(note, className="metric-note"))
    return html.Div(children, className="metric-card")


def build_visit_table(report):
    buildings = report["buildings"]
    rows = []

    for order, building_number in enumerate(report["visit_order"], start=1):
        visit = buildings[building_number]

        rows.append(
            html.Tr([
                html.Td(order),
                html.Td(f"Building {building_number}"),
                html.Td(visit["recording"]),
                html.Td(visit["activity"]),
                html.Td(html.Span(visit["result"], className=status_class(visit["result"]))),
                html.Td(visit.get("priority") or "—"),
                html.Td(f"Caregiver {visit['caregiver_number']}"),
                html.Td(display_time(visit.get("alert_seconds"))),
                html.Td(display_time(visit.get("decision_seconds"))),
                html.Td(display_time(visit.get("dispatch_seconds"))),
                html.Td(display_time(visit.get("arrival_seconds"))),
                html.Td(display_time(visit.get("response_seconds"))),
            ])
        )

    if not rows:
        return html.P("This scenario produced no Error or Review visits.", className="muted")

    header = html.Tr([
        html.Th("#"),
        html.Th("Building"),
        html.Th("Recording"),
        html.Th("Activity"),
        html.Th("Result"),
        html.Th("Priority"),
        html.Th("Caregiver"),
        html.Th("Alert"),
        html.Th("Decision"),
        html.Th("Depart"),
        html.Th("Arrive"),
        html.Th("Alert → arrival"),
    ])

    return html.Div(
        html.Table([
            html.Thead(header),
            html.Tbody(rows),
        ]),
        className="table-wrap",
    )


def build_comparison_table(first_come_report, urgency_report):
    first = build_metrics(first_come_report)
    urgent = build_metrics(urgency_report)

    def row(label, first_value, urgent_value):
        return html.Tr([
            html.Td(label),
            html.Td(first_value),
            html.Td(urgent_value),
        ])

    return html.Div(
        html.Table([
            html.Thead(html.Tr([
                html.Th("Metric"),
                html.Th("Policy A · First come"),
                html.Th("Policy B · Urgency first"),
            ])),
            html.Tbody([
                row("Visits", first["visits"], urgent["visits"]),
                row("Errors", first["errors"], urgent["errors"]),
                row("Reviews", first["reviews"], urgent["reviews"]),
                row(
                    "Median alert → arrival",
                    display_time(first["median_response"]),
                    display_time(urgent["median_response"]),
                ),
                row(
                    "Longest alert → arrival",
                    display_time(first["longest_response"]),
                    display_time(urgent["longest_response"]),
                ),
                row(
                    "Total travel time",
                    display_time(first["total_travel"]),
                    display_time(urgent["total_travel"]),
                ),
            ]),
        ]),
        className="table-wrap comparison-table",
    )


# ---------------------------------------------------------
# DASH APP
# ---------------------------------------------------------

app = Dash(__name__)
app.title = "Smart Care Command Center"

app.index_string = app.index_string.replace("</head>", """
<style>
:root {
    --navy: #123b68;
    --blue: #1667b1;
    --blue-soft: #eaf4ff;
    --ink: #19334d;
    --muted: #687d92;
    --line: #d8e3ed;
    --panel: #ffffff;
    --canvas: #f4f7fb;
    --error: #b42318;
    --error-bg: #feeceb;
    --review: #9a6700;
    --review-bg: #fff3cd;
    --normal: #1b6e3c;
    --normal-bg: #e8f6ee;
    --unknown: #596579;
    --unknown-bg: #edf1f5;
}

* { box-sizing: border-box; }
body {
    margin: 0;
    background: var(--canvas);
    color: var(--ink);
    font: 15px/1.5 Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}
main { max-width: 1380px; margin: 0 auto; padding: 28px 22px 48px; }

.hero {
    background: linear-gradient(135deg, #0f3158 0%, #165d9d 100%);
    color: white;
    padding: 30px 34px;
    border-radius: 20px;
    box-shadow: 0 14px 36px rgba(18, 59, 104, .16);
}
.hero h1 { margin: 0; font-size: clamp(30px, 4vw, 44px); line-height: 1.08; }
.hero p { margin: 10px 0 0; max-width: 850px; color: #dcecff; font-size: 16px; }

.panel {
    background: var(--panel);
    border: 1px solid var(--line);
    border-radius: 16px;
    padding: 22px;
    margin-top: 18px;
    box-shadow: 0 5px 18px rgba(31, 61, 92, .04);
}

.panel h2 { margin: 0 0 6px; font-size: 21px; }
.panel h3 { margin: 0 0 10px; font-size: 17px; }
.muted { color: var(--muted); }

.control-grid {
    display: grid;
    grid-template-columns: minmax(150px, .8fr) minmax(170px, .9fr) minmax(260px, 1.5fr) auto;
    gap: 14px;
    align-items: end;
}
.field label { display: block; font-weight: 700; margin-bottom: 7px; }
#seed { width: 100%; min-height: 38px; padding: 8px 10px; border: 1px solid #b8c9d9; border-radius: 7px; }
button {
    min-height: 40px;
    border: 0;
    border-radius: 8px;
    padding: 0 18px;
    background: var(--blue);
    color: white;
    font: inherit;
    font-weight: 700;
    cursor: pointer;
}
button:hover { filter: brightness(.95); }
:focus-visible { outline: 3px solid #76baff; outline-offset: 2px; }

.scenario-line {
    display: flex;
    flex-wrap: wrap;
    gap: 8px 16px;
    margin-top: 14px;
    color: var(--muted);
}
.scenario-line strong { color: var(--ink); }

.metrics {
    display: grid;
    grid-template-columns: repeat(6, minmax(120px, 1fr));
    gap: 12px;
    margin-top: 18px;
}
.metric-card {
    background: white;
    border: 1px solid var(--line);
    border-radius: 14px;
    padding: 16px;
}
.metric-label { color: var(--muted); font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: .04em; }
.metric-value { margin-top: 5px; font-size: 25px; font-weight: 800; line-height: 1.1; }
.metric-note { margin-top: 5px; color: var(--muted); font-size: 12px; }

.two-column {
    display: grid;
    grid-template-columns: minmax(0, 2fr) minmax(300px, .9fr);
    gap: 18px;
    align-items: start;
}

.policy-note {
    background: var(--blue-soft);
    border: 1px solid #bfdcff;
    border-radius: 12px;
    padding: 14px 16px;
    margin-top: 12px;
}
.policy-note strong { color: #104b82; }

.table-wrap { width: 100%; overflow-x: auto; }
table { width: 100%; border-collapse: collapse; margin-top: 14px; min-width: 760px; }
th, td { border-bottom: 1px solid var(--line); padding: 10px 9px; text-align: left; vertical-align: middle; white-space: nowrap; }
th { background: #f6f9fc; color: #445c73; font-size: 12px; text-transform: uppercase; letter-spacing: .03em; }
tbody tr:hover { background: #fafcff; }
.comparison-table table { min-width: 620px; }

.status { display: inline-block; padding: 3px 8px; border-radius: 999px; font-size: 12px; font-weight: 800; }
.status-error { color: var(--error); background: var(--error-bg); }
.status-review { color: var(--review); background: var(--review-bg); }
.status-normal { color: var(--normal); background: var(--normal-bg); }
.status-unknown { color: var(--unknown); background: var(--unknown-bg); }

.detail-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(130px, 1fr));
    gap: 10px;
    margin: 14px 0;
}
.detail-item { background: #f7f9fc; border-radius: 10px; padding: 12px; }
.detail-item span { display: block; color: var(--muted); font-size: 12px; }
.detail-item strong { display: block; margin-top: 3px; }

details { margin-top: 16px; border-top: 1px solid var(--line); padding-top: 14px; }
summary { cursor: pointer; font-weight: 700; }

.lookup-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.lookup-result { margin-top: 12px; font-size: 18px; font-weight: 800; }

@media (max-width: 1100px) {
    .metrics { grid-template-columns: repeat(3, 1fr); }
    .two-column { grid-template-columns: 1fr; }
}

@media (max-width: 760px) {
    main { padding: 18px 12px 36px; }
    .hero { padding: 24px 20px; border-radius: 14px; }
    .control-grid { grid-template-columns: 1fr; }
    .metrics { grid-template-columns: repeat(2, 1fr); }
    .detail-grid { grid-template-columns: repeat(2, 1fr); }
    .lookup-grid { grid-template-columns: 1fr; }
}
</style></head>""")


app.layout = html.Main([
    html.Header([
        html.H1("Smart Care Command Center"),
        html.P(
            "Compare caregiver dispatch policies across the same seeded 44-building workload, "
            "then inspect the visit sequence and the sensor recording behind each decision."
        ),
    ], className="hero"),

    dcc.Store(id="scenario-settings"),

    html.Section([
        html.H2("Run dispatch scenario"),
        html.P(
            "The same seed keeps recording assignments and start offsets fixed so policy and staffing changes are comparable.",
            className="muted",
        ),
        html.Div([
            html.Div([
                html.Label("Seed", htmlFor="seed"),
                dcc.Input(id="seed", type="number", value=100, step=1),
            ], className="field"),

            html.Div([
                html.Label("Caregivers", htmlFor="caregiver-count"),
                dcc.Dropdown(
                    id="caregiver-count",
                    options=[
                        {"label": "1 caregiver", "value": 1},
                        {"label": "2 caregivers", "value": 2},
                        {"label": "3 caregivers", "value": 3},
                    ],
                    value=1,
                    clearable=False,
                ),
            ], className="field"),

            html.Div([
                html.Label("Detailed policy", htmlFor="policy"),
                dcc.Dropdown(
                    id="policy",
                    options=[
                        {"label": POLICY_LABELS["first_come"], "value": "first_come"},
                        {"label": POLICY_LABELS["urgency_first"], "value": "urgency_first"},
                    ],
                    value="first_come",
                    clearable=False,
                ),
            ], className="field"),

            html.Button("Run scenario", id="run-scenario", n_clicks=0),
        ], className="control-grid"),
        html.Div(id="scenario-line", className="scenario-line"),
    ], className="panel"),

    html.Div(id="metric-cards", className="metrics"),

    html.Div([
        html.Section([
            html.H2("Selected policy · visit queue"),
            html.P(
                "Only Error and Review results create visits. Times are relative to the simulation start.",
                className="muted",
            ),
            html.Div(id="visit-table"),
        ], className="panel"),

        html.Div([
            html.Section([
                html.H2("A vs B · same workload"),
                html.P(
                    "This comparison holds the seed and caregiver count constant. Deadlines and Policy C are not wired in yet.",
                    className="muted",
                ),
                html.Div(id="policy-comparison"),
                html.Div([
                    html.Strong("Current scope: "),
                    "Policies A and B use the shared waiting queue. The 15/30/45-minute targets, alternate target sets, late-rate reporting, and least-time-to-spare policy come next.",
                ], className="policy-note"),
            ], className="panel"),

            html.Section([
                html.H2("Travel time lookup"),
                html.Div([
                    html.Div([
                        html.Label("From", htmlFor="from-house"),
                        dcc.Dropdown(id="from-house", options=location_options, value=0, clearable=False),
                    ], className="field"),
                    html.Div([
                        html.Label("To", htmlFor="to-house"),
                        dcc.Dropdown(id="to-house", options=location_options, value=1, clearable=False),
                    ], className="field"),
                ], className="lookup-grid"),
                html.Div(id="travel-time-output", className="lookup-result"),
            ], className="panel"),
        ]),
    ], className="two-column"),

    html.Section([
        html.H2("Building drilldown"),
        html.P(
            "Inspect the detector result, dispatch timing, and underlying sensor events for any building in the selected run.",
            className="muted",
        ),
        html.Div([
            html.Label("Resident building", htmlFor="building"),
            dcc.Dropdown(
                id="building",
                options=resident_options,
                value=1,
                clearable=False,
            ),
        ], className="field"),
        html.Div(id="building-detail"),
    ], className="panel"),
])


# ---------------------------------------------------------
# RUN SELECTED SCENARIO + A/B COMPARISON
# ---------------------------------------------------------

@app.callback(
    Output("scenario-settings", "data"),
    Output("scenario-line", "children"),
    Output("metric-cards", "children"),
    Output("visit-table", "children"),
    Output("policy-comparison", "children"),
    Input("run-scenario", "n_clicks"),
    State("seed", "value"),
    State("caregiver-count", "value"),
    State("policy", "value"),
)
def run_scenario(n_clicks, seed, caregiver_count, policy):
    try:
        if seed is None or int(seed) != seed:
            raise ValueError("Seed must be a whole number.")

        seed = int(seed)
        caregiver_count = int(caregiver_count)

        selected_report = Simulation(events).run(
            seed,
            caregiver_count=caregiver_count,
            policy=policy,
        )

        first_report = Simulation(events).run(
            seed,
            caregiver_count=caregiver_count,
            policy="first_come",
        )

        urgency_report = Simulation(events).run(
            seed,
            caregiver_count=caregiver_count,
            policy="urgency_first",
        )

    except (TypeError, ValueError) as error:
        return (
            None,
            html.Span(f"Cannot run scenario: {error}"),
            [],
            html.P("Fix the scenario settings and run again.", className="muted"),
            [],
        )

    metrics = build_metrics(selected_report)

    settings = {
        "seed": seed,
        "caregiver_count": caregiver_count,
        "policy": policy,
    }

    scenario_line = [
        html.Span([html.Strong("Seed: "), str(seed)]),
        html.Span([html.Strong("Staffing: "), f"{caregiver_count} caregiver(s)"]),
        html.Span([html.Strong("Policy: "), POLICY_LABELS[policy]]),
    ]

    cards = [
        metric_card("Buildings", "44"),
        metric_card("Visits", str(metrics["visits"]), "Error + Review"),
        metric_card("Errors", str(metrics["errors"])),
        metric_card("Reviews", str(metrics["reviews"])),
        metric_card("Median response", display_time(metrics["median_response"]), "alert → arrival"),
        metric_card("Longest response", display_time(metrics["longest_response"]), "alert → arrival"),
    ]

    return (
        settings,
        scenario_line,
        cards,
        build_visit_table(selected_report),
        build_comparison_table(first_report, urgency_report),
    )


# ---------------------------------------------------------
# BUILDING DRILLDOWN
# ---------------------------------------------------------

@app.callback(
    Output("building-detail", "children"),
    Input("scenario-settings", "data"),
    Input("building", "value"),
)
def show_building(settings, building):
    if not settings or building is None:
        return html.P("Run a scenario to inspect a building.", className="muted")

    report = Simulation(events).run(
        settings["seed"],
        caregiver_count=settings["caregiver_count"],
        policy=settings["policy"],
    )

    result = report["buildings"][building]
    recording_events = result["replayed_events"].fillna("")

    detail_items = [
        ("Recording", result["recording"]),
        ("Activity", result["activity"]),
        ("Result", result["result"]),
        ("Priority", result.get("priority") or "—"),
    ]

    if "alert_seconds" in result:
        detail_items.extend([
            ("Caregiver", f"Caregiver {result['caregiver_number']}"),
            ("Alert", display_time(result["alert_seconds"])),
            ("Decision", display_time(result["decision_seconds"])),
            ("Arrival", display_time(result["arrival_seconds"])),
            ("Response", display_time(result["response_seconds"])),
            ("Travel", display_time(result["travel_seconds"])),
            ("From", NAMES[result["from_building"]]),
        ])
    else:
        detail_items.append(("Dispatch", "No visit required"))

    detail_grid = html.Div([
        html.Div([
            html.Span(label),
            html.Strong(value),
        ], className="detail-item")
        for label, value in detail_items
    ], className="detail-grid")

    sensor_rows = []
    for _, event in recording_events.iterrows():
        sensor_rows.append(html.Tr([
            html.Td(str(event["date"])),
            html.Td(str(event["time"])),
            html.Td(str(event["sensor"])),
            html.Td(str(event["message"])),
        ]))

    sensor_table = html.Div(
        html.Table([
            html.Thead(html.Tr([
                html.Th("Date"),
                html.Th("Time"),
                html.Th("Sensor"),
                html.Th("Message"),
            ])),
            html.Tbody(sensor_rows),
        ]),
        className="table-wrap",
    )

    return [
        html.Div([
            html.H3(f"Building {building}"),
            html.Span(result["result"], className=status_class(result["result"])),
        ]),
        detail_grid,
        html.Details([
            html.Summary(f"View {len(sensor_rows)} sensor events"),
            sensor_table,
        ]),
    ]


# ---------------------------------------------------------
# TRAVEL LOOKUP
# ---------------------------------------------------------

@app.callback(
    Output("travel-time-output", "children"),
    Input("from-house", "value"),
    Input("to-house", "value"),
)
def show_travel_time(from_house, to_house):
    if from_house is None or to_house is None:
        return "Choose both locations."

    seconds = travel_time(from_house, to_house)
    return f"{format_time(seconds)} min:sec"


if __name__ == "__main__":
    app.run()
