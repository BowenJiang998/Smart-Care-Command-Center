# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 12/9/2026
# Description: GUI helper (AI-assisted, GUI only). Draws the neighborhood playback map with Plotly
# and works out what each robot and alert is doing at a chosen second of the simulated day.
# It only reads the finished dispatch report; it does not schedule, dispatch, or score anything.

import math

import plotly.graph_objects as go

from distance import NAMES, Positions, carerobot_house
from route_map import ROADS

# One colour per robot, reused if there are more robots than colours.
ROBOT_COLORS = ["#127f91", "#7754bb", "#bd5278", "#3465ac", "#82722c", "#526b45"]

# The map is drawn on a 920 x 880 canvas; road positions in meters are scaled onto it.
CANVAS_WIDTH, CANVAS_HEIGHT = 920, 880
CENTER_X, CENTER_Y, SCALE = 460, 440, 0.75


def robot_color(robot):
    """Colour used for a robot on the map and on its fleet card."""
    return ROBOT_COLORS[(robot - 1) % len(ROBOT_COLORS)]


def clock(seconds):
    """Format seconds since midnight as HH:MM:SS, adding 'Day 2' after midnight."""
    seconds = max(0, int(seconds))
    day, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    text = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    return f"Day {day + 1} · {text}" if day else text


def canvas_point(location):
    """Convert a location's road-map position (meters) into canvas coordinates."""
    x, y = Positions[location]
    return (CENTER_X + x * SCALE, CENTER_Y - y * SCALE)


def rect_path(x, y, width, height, dx=0, dy=0, angle=0, pivot=(0, 0)):
    """SVG path for a rectangle, optionally rotated (degrees) around a pivot, then moved by dx, dy."""
    corners = [(x, y), (x + width, y), (x + width, y + height), (x, y + height)]
    turn = math.radians(angle)
    points = []
    for cx, cy in corners:
        rx, ry = cx - pivot[0], cy - pivot[1]
        points.append((pivot[0] + rx * math.cos(turn) - ry * math.sin(turn) + dx,
                       pivot[1] + rx * math.sin(turn) + ry * math.cos(turn) + dy))
    return "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in points) + " Z"


def shape(path, fill, line_color=None, line_width=0, opacity=1):
    """A filled path shape in canvas coordinates."""
    return dict(type="path", path=path, xref="x", yref="y", fillcolor=fill, opacity=opacity,
                line=dict(color=line_color or fill, width=line_width), layer="above")


def circle(cx, cy, radius_x, radius_y, fill, line_color, line_width, opacity=1):
    """A circle (or ellipse) shape in canvas coordinates."""
    return dict(type="circle", xref="x", yref="y", x0=cx - radius_x, x1=cx + radius_x,
                y0=cy - radius_y, y1=cy + radius_y, fillcolor=fill, opacity=opacity,
                line=dict(color=line_color, width=line_width), layer="above")


def _static_scene():
    """Build the parts of the map that never change: park, roads, houses and labels."""
    shapes = [
        # Green park in the middle of the ring of houses.
        dict(type="circle", xref="x", yref="y", x0=170, x1=750, y0=150, y1=730,
             fillcolor="#dfecdf", line=dict(width=0), layer="below"),
        dict(type="circle", xref="x", yref="y", x0=250, x1=670, y0=230, y1=650,
             fillcolor="rgba(0,0,0,0)", line=dict(color="#d5e5d6", width=1), layer="below"),
    ]

    # Every road as one wide grey line plus a dashed white centre line (None separates roads).
    road_x, road_y = [], []
    for start, end in ROADS.edges():
        (x0, y0), (x1, y1) = canvas_point(start), canvas_point(end)
        road_x += [x0, x1, None]
        road_y += [y0, y1, None]
    traces = [
        go.Scatter(x=road_x, y=road_y, mode="lines", line=dict(color="#c9d4cc", width=14),
                   hoverinfo="skip", showlegend=False),
        go.Scatter(x=road_x, y=road_y, mode="lines", line=dict(color="#f8fbf6", width=2, dash="dot"),
                   hoverinfo="skip", showlegend=False),
    ]

    # House icons: roof and walls, door, and window, each combined into one path for speed.
    walls, doors, windows = [], [], []
    for location in range(len(NAMES)):
        x, y = canvas_point(location)
        if location == carerobot_house:
            shapes.append(shape(f"M{x - 13},{y - 10} H{x + 13} V{y + 13} H{x - 13} Z", "#203f58", "#5c7465", 1.5))
            shapes.append(shape(rect_path(x - 3, y + 4, 6, 9), "#85d6dc"))
        else:
            walls.append(f"M{x - 13},{y - 2} L{x},{y - 14} L{x + 13},{y - 2} V{y + 13} H{x - 13} Z")
            doors.append(rect_path(x - 3, y + 4, 6, 9))
        windows.append(rect_path(x + 5, y, 4, 4))
    shapes.append(shape(" ".join(walls), "#fff9ec", "#5c7465", 1.5))
    shapes.append(shape(" ".join(doors), "#b98759"))
    shapes.append(shape(" ".join(windows), "#a5d9e6"))

    # Building numbers sit just outside each house, away from the centre.
    label_x, label_y, labels = [], [], []
    for location in range(len(NAMES)):
        x, y = canvas_point(location)
        length = math.hypot(x - CENTER_X, y - CENTER_Y) or 1
        label_x.append(x + (x - CENTER_X) / length * 39)
        label_y.append(y + (y - CENTER_Y) / length * 39)
        labels.append("<b>BASE</b>" if location == carerobot_house else f"<b>{location}</b>")
    traces.append(go.Scatter(x=label_x, y=label_y, mode="text", text=labels,
                             textfont=dict(color="#254a3b", size=14), hoverinfo="skip", showlegend=False))

    annotations = [
        dict(x=CENTER_X, y=422, text="<b>S M A R T   C A R E</b>", showarrow=False,
             font=dict(size=28, color="#537b65")),
        dict(x=CENTER_X, y=446, text="N E I G H B O R H O O D  /  4 4  H O M E S", showarrow=False,
             font=dict(size=11, color="#638573")),
        dict(x=CENTER_X, y=468, text="Playback of a completed scenario", showarrow=False,
             font=dict(size=11, color="#638573")),
    ]
    return shapes, traces, annotations


# Built once when the app starts, then reused for every frame.
STATIC_SHAPES, STATIC_TRACES, STATIC_ANNOTATIONS = _static_scene()


def base_figure(selected=None, alerts=None):
    """The neighborhood map with house halos showing the selected building and any alerts."""
    alerts = alerts or {}
    fig = go.Figure(data=list(STATIC_TRACES))

    # White halo behind each house: teal when selected, orange when it has an alert.
    halos = []
    for location in range(len(NAMES)):
        x, y = canvas_point(location)
        if location == selected:
            color, width = "#007e90", 4
        elif location in alerts:
            color, width = "#c66d32", 4
        else:
            color, width = "#b8cbbd", 2
        halos.append(circle(x, y, 23, 23, "#ffffff", color, width))

    # Priority badge (P1, P2, P3) above any house with an alert.
    if alerts:
        points = [canvas_point(location) for location in alerts]
        fig.add_scatter(x=[x for x, y in points], y=[y - 30 for x, y in points], mode="text",
                        text=[f"<b>{priority}</b>" for priority in alerts.values()],
                        textfont=dict(color="#a54825", size=13), hoverinfo="skip", showlegend=False)

    # Invisible click targets over each house so a click opens the building inspector.
    points = [canvas_point(location) for location in range(len(NAMES))]
    fig.add_scatter(x=[x for x, y in points], y=[y for x, y in points], mode="markers",
                    marker=dict(size=40, color="rgba(0,0,0,0)"), customdata=list(range(len(NAMES))),
                    hovertext=NAMES, hovertemplate="%{hovertext}<extra>Click for details</extra>",
                    showlegend=False)

    fig.update_layout(
        autosize=True, margin=dict(t=0, b=0, l=0, r=0),
        font=dict(family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"), shapes=halos + STATIC_SHAPES,
        annotations=list(STATIC_ANNOTATIONS), plot_bgcolor="#e9f2eb", paper_bgcolor="#e9f2eb",
        uirevision="neighborhood", clickmode="event", dragmode=False, showlegend=False,
        hoverlabel=dict(bgcolor="#16364b", font=dict(color="white")),
        xaxis=dict(visible=False, range=[0, CANVAS_WIDTH], fixedrange=True),
        yaxis=dict(visible=False, range=[CANVAS_HEIGHT, 0], fixedrange=True, scaleanchor="x", scaleratio=1))
    return fig


def add_robot(fig, robot, x, y, walking=False, step=0.0):
    """Draw one blocky robot character with its 'Robot N' name tag at canvas position (x, y)."""
    color = robot_color(robot)
    # Small sideways offset so robots standing on the same house do not cover each other.
    x += ((robot - 1) % 5 - 2) * 7
    # While walking the robot bobs up and down and swings its legs.
    bob = math.sin(step) * 1.5 if walking else 0
    swing = math.sin(step) * 20 if walking else 0
    y += bob - 5

    pieces = [
        circle(x, y + 8, 12, 4, "#12394e", "#12394e", 0, opacity=0.16),
        shape(rect_path(-7, -7, 6, 15, x, y, swing, (-4, -6)) + " " +
              rect_path(1, -7, 6, 15, x, y, -swing, (4, -6)), "#294b68"),
        shape(rect_path(-15, -23, 5, 18, x, y) + " " + rect_path(10, -23, 5, 18, x, y), color),
        shape(rect_path(-10, -25, 20, 21, x, y), color, "#ffffff", 1),
        shape(rect_path(-8, -42, 16, 16, x, y), "#f0c68d", "#bc8c57", 1),
        shape(f"M{x - 8},{y - 36} V{y - 42} H{x + 8} V{y - 36} L{x + 2},{y - 39} Z", "#493c35"),
        circle(x - 3, y - 33, 1, 1, "#263746", "#263746", 0),
        circle(x + 3, y - 33, 1, 1, "#263746", "#263746", 0),
        shape(rect_path(-22, -59, 44, 14, x, y), "#16364b"),
    ]
    fig.layout.shapes = list(fig.layout.shapes) + pieces
    fig.add_annotation(x=x, y=y - 14, text=f"<b>{robot}</b>", showarrow=False,
                       font=dict(color="white", size=9))
    fig.add_annotation(x=x, y=y - 52, text=f"Robot {robot}", showarrow=False,
                       font=dict(color="white", size=9))


def point_along(path, edge_meters, fraction):
    """Return the canvas point that is `fraction` (0 to 1) of the way along a road path."""
    if len(path) < 2:
        return canvas_point(path[0])
    # Distance in meters the robot has covered so far on this trip.
    remaining = max(0.0, min(1.0, fraction)) * sum(edge_meters)
    for index, meters in enumerate(edge_meters):
        if remaining <= meters or index == len(edge_meters) - 1:
            share = remaining / meters if meters else 1
            (x0, y0), (x1, y1) = canvas_point(path[index]), canvas_point(path[index + 1])
            return (x0 + (x1 - x0) * share, y0 + (y1 - y0) * share)
        remaining -= meters
    return canvas_point(path[-1])


def trips_by_robot(display):
    """Group the report's trips by robot, each robot's trips in departure order."""
    grouped = {robot: [] for robot in range(1, display["robot_count"] + 1)}
    for trip in display["trips"]:
        grouped[trip["robot"]].append(trip)
    for trips in grouped.values():
        trips.sort(key=lambda trip: trip["depart"])
    return grouped


def robot_at(robot_trips, base, seconds):
    """Return what one robot is doing at a moment: its mode, location and current trip."""
    location = base
    for trip in robot_trips:
        if seconds < trip["decision"]:
            break
        if seconds < trip["depart"]:
            return {"mode": "Preparing", "location": trip["origin"], "trip": trip}
        if seconds < trip["arrive"]:
            return {"mode": "Traveling", "location": None, "trip": trip}
        if seconds < trip["available"]:
            return {"mode": "Assisting", "location": trip["destination"], "trip": trip}
        location = trip["destination"]
    return {"mode": "Available", "location": location, "trip": None}


def alert_phase(activity, trip, seconds):
    """Return an alert's display phase at a moment, or None if it has not been raised yet."""
    if "alert_seconds" not in activity or seconds < activity["alert_seconds"]:
        return None
    if not trip or seconds < trip["decision"]:
        return "Waiting"
    if seconds < trip["depart"]:
        return "Preparing"
    if seconds < trip["arrive"]:
        return "En route"
    if seconds < trip["available"]:
        return "Assisting"
    return "Completed"


def snapshot(display, seconds):
    """Everything the page shows for one moment: robot states and waiting/active alerts."""
    trip_by_id = {trip["id"]: trip for trip in display["trips"]}
    robots = {robot: robot_at(trips, display["base"], seconds)
              for robot, trips in trips_by_robot(display).items()}

    waiting, active, completed, alerts = [], [], 0, {}
    for event_id, activity in display["activities"].items():
        trip = trip_by_id.get(event_id)
        phase = alert_phase(activity, trip, seconds)
        if phase is None:
            continue
        if phase == "Completed":
            completed += 1
            continue
        item = {"id": event_id, "activity": activity, "trip": trip, "phase": phase}
        (waiting if phase == "Waiting" else active).append(item)
        alerts.setdefault(activity["building"], activity.get("priority") or "Alert")

    # Cards are listed by alert time, not by any new dispatch ranking.
    def order(item):
        return (item["activity"]["alert_seconds"], item["id"])
    waiting.sort(key=order)
    active.sort(key=order)
    return {"robots": robots, "waiting": waiting, "active": active,
            "completed": completed, "alerts": alerts, "trip_by_id": trip_by_id}


def scene_figure(display, seconds, selected=None, walking=False):
    """The playback map at one moment: alerts, active routes and robots."""
    if not display:
        return base_figure(selected)
    state = snapshot(display, seconds)
    fig = base_figure(selected, state["alerts"])

    for robot, status in state["robots"].items():
        if status["mode"] == "Traveling":
            trip = status["trip"]
            # Highlight the whole road route of a trip in progress.
            path_points = [canvas_point(location) for location in trip["path"]]
            fig.add_scatter(x=[x for x, y in path_points], y=[y for x, y in path_points], mode="lines",
                            line=dict(color=robot_color(robot), width=5), opacity=0.8,
                            hoverinfo="skip", showlegend=False)
            span = max(trip["arrive"] - trip["depart"], 0.001)
            x, y = point_along(trip["path"], trip["edge_meters"], (seconds - trip["depart"]) / span)
        else:
            x, y = canvas_point(status["location"])
        add_robot(fig, robot, x, y, walking and status["mode"] == "Traveling", seconds / 9)
    return fig


def next_event(display, seconds):
    """The next moment after `seconds` when an alert is raised or a robot changes what it is doing."""
    moments = [activity["alert_seconds"] for activity in display["activities"].values()
               if "alert_seconds" in activity]
    for trip in display["trips"]:
        moments += [trip["decision"], trip["depart"], trip["arrive"], trip["available"]]
    later = [moment for moment in moments if moment > seconds + 0.01]
    return min(later + [display["end"]])
