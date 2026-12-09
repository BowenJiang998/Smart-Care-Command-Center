# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 12/5/2026
# Description: core simulated carerobot arrivals against the dispatch response targets

TARGET_MINUTES = {
    "Cooking Error": 25,
    "Other Error": 35,
    "Review": 45,
}


def score_visit(visit):
    """Return the response target and outcome for a dispatched visit."""
    if visit["result"] == "Review":
        group = "Review"
    elif visit["result"] == "Error":
        group = "Cooking Error" if visit["activity"] == "Cooking" else "Other Error"
    else:
        raise ValueError("Only Error and Review visits have response targets.")

    target_seconds = TARGET_MINUTES[group] * 60
    response_seconds = visit["response_seconds"]
    return {
        "group": group,
        "target_seconds": target_seconds,
        "deadline_seconds": visit["alert_seconds"] + target_seconds,
        "response_seconds": response_seconds,
        "late": response_seconds > target_seconds,
    }


def score_report(report):
    """Score a Simulation.run() report without modifying it."""
    visits = {}
    groups = {
        group: {"visits": 0, "late": 0, "late_rate": None}
        for group in (*TARGET_MINUTES, "Total")
    }

    for building in report["visit_order"]:
        score = score_visit(report["buildings"][building])
        visits[building] = score
        for group in (score["group"], "Total"):
            groups[group]["visits"] += 1
            groups[group]["late"] += int(score["late"])

    for totals in groups.values():
        if totals["visits"]:
            totals["late_rate"] = totals["late"] / totals["visits"]

    return {"visits": visits, "groups": groups}


def format_late_rate(totals):
    if totals["late_rate"] is None:
        return "—"
    return f"{totals['late']}/{totals['visits']} ({totals['late_rate']:.1%})"
