# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 12/3/2026
# Description: This class assigns recordings to 44 resident buildings and dispatches caregivers using a selectable waiting-queue policy.

# Convert the detector's simulated activity priorities into sortable numbers.
from route_map import travel_time
from responseScoring import TARGET_MINUTES

PRIORITY_RANK = {
    "P1": 1,
    "P2": 2,
    "P3": 3,
}


def _first_come_key(alert, buildings, robot_at=None):
    """
    Policy A: first come, first served.

    Choose the waiting alert with the earliest alert time.
    Break an exact tie with the lower building number.
    """
    return (
        alert["alert_seconds"],
        alert["building"],
    )


def _urgency_first_key(alert, buildings, robot_at=None):
    """
    Policy B: urgency first.

    Order:
        1. Cooking Error
        2. Other Errors
        3. Reviews

    Inside each group:
        activity priority P1 -> P2 -> P3,
        then earliest alert time,
        then lower building number.
    """
    building = alert["building"]
    visit = buildings[building]
    result = visit["result"]
    activity = visit["activity"]

    if result == "Error" and activity == "Cooking":
        urgency_group = 0
    elif result == "Error":
        urgency_group = 1
    elif result == "Review":
        urgency_group = 2
    else:
        # Normal and Unknown should never enter the dispatch queue,
        # but leave a defensive fallback at the end of the ordering.
        urgency_group = 3

    activity_priority = PRIORITY_RANK.get(visit.get("priority"), 99)

    return (
        urgency_group,
        activity_priority,
        alert["alert_seconds"],
        building,
    )


def _closest_first_key(alert, buildings, robot_at=None):
    """
    Policy C: closest first.

    Choose the waiting alert the free robot can reach fastest
    from the building where it is right now.
    """
    return (
        travel_time(robot_at, alert["building"]),
        alert["alert_seconds"],
        alert["building"],
    )



def _deadline_first_key(alert, buildings, robot_at=None):
    """
    Policy D: deadline first.

    Every alert has a response target time:
        Cooking Error 25 min, Other Error 35 min, Review 45 min.
    Choose the waiting alert whose deadline comes soonest.

    """
    if alert["result"] == "Review":
        group = "Review"
    elif alert["activity"] == "Cooking":
        group = "Cooking Error"
    else:
        group = "Other Error"

    deadline = alert["alert_seconds"] + TARGET_MINUTES[group] * 60
    return (
        deadline,
        alert["building"],
    )


POLICY_KEYS = {
    "first_come": _first_come_key,
    "urgency_first": _urgency_first_key,
    "closest_first": _closest_first_key,
    "deadline_first": _deadline_first_key,
}


def validate_policy(policy):
    """Check the policy name before starting a simulation."""
    if policy not in POLICY_KEYS:
        raise ValueError(f"Unknown policy. Use one of: {', '.join(POLICY_KEYS)}.")


def choose_alert(waiting_alerts, buildings, policy):
    """Return the next alert from a nonempty waiting queue."""
    validate_policy(policy)
    ranking_key = POLICY_KEYS[policy]
    return min(waiting_alerts, key=lambda alert: ranking_key(alert, buildings))
