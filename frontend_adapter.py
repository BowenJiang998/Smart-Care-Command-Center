"""Presentation adapter only: expose existing reports and team route geometry.

No detector, scheduling, assignment, escalation, or scoring rules are implemented here.
"""
from copy import deepcopy

from distance import NAMES, Positions, carerobot_house
from route_map import ROADS, road_path


def report_for_display(run, policy):
    report = run["reports"][policy]
    activities = deepcopy(report["activities"])
    trips = []
    end_times = [86400]
    for event_id in report["order"]:
        visit = activities[event_id]
        # This uses the team's existing route helper; it does not implement a route policy.
        path = road_path(visit["from_building"], visit["building"])
        trips.append({
            "id": event_id, "robot": visit["carerobot_number"],
            "origin": visit["from_building"], "destination": visit["building"],
            "decision": visit["decision_seconds"], "depart": visit["dispatch_seconds"],
            "arrive": visit["arrival_seconds"], "available": visit["available_seconds"],
            "path": list(path),
            "edge_meters": [ROADS[a][b]["meters"] for a, b in zip(path, path[1:])],
        })
        end_times.append(visit["available_seconds"])
    return {
        "policy": policy, "day": run["day"], "number": run["number"],
        "robot_count": run["robot_count"], "base": carerobot_house,
        "locations": [{"id": i, "name": name, "x": Positions[i][0], "y": Positions[i][1]}
                      for i, name in enumerate(NAMES)],
        "roads": [[a, b] for a, b in ROADS.edges()],
        "activities": activities, "trips": trips, "end": max(end_times),
    }
