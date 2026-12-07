# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 11/18/2026
# Description: This program tests our app functionalities

import pytest
from copy import deepcopy

from peakdemand import adjust_start_time, apply_demand
from policy import choose_alert
from responseScoring import score_visit, score_report


# Test 1: Demand compression
@pytest.mark.parametrize("level, expected", [
    ("normal", 43200),
    ("high", 14400),
    ("peak", 7200)
])
def test_demand_compression(level, expected):
    assert adjust_start_time(43200, level) == expected


# Test 2: Original schedule and alert delays are preserved
@pytest.mark.parametrize("level", ["normal", "high", "peak"])
def test_schedule_preservation(level):
    schedule = {
        "B01-01": {
            "building": 1,
            "start_seconds": 600,
            "alert_seconds": 660
        },
        "B02-01": {
            "building": 2,
            "start_seconds": 1200
        }
    }

    original = deepcopy(schedule)
    adjusted = apply_demand(schedule, level)

    assert schedule == original
    assert len(adjusted) == len(schedule)

    activity = adjusted["B01-01"]

    assert activity["alert_seconds"] - activity["start_seconds"] == 60
    assert "alert_seconds" not in adjusted["B02-01"]


# Test 3: Dispatch policy selection
@pytest.mark.parametrize("policy, expected", [
    ("first_come", 1),
    ("urgency_first", 2)
])
def test_dispatch_policy(policy, expected):
    buildings = {
        1: {
            "activity": "Cleaning",
            "result": "Review",
            "priority": "P3"
        },
        2: {
            "activity": "Cooking",
            "result": "Error",
            "priority": "P1"
        }
    }

    waiting_alerts = [
        {"building": 1, "alert_seconds": 120},
        {"building": 2, "alert_seconds": 360}
    ]

    selected = choose_alert(waiting_alerts, buildings, policy)

    assert selected["building"] == expected


# Test 4: Tie-breaking between identical alerts
@pytest.mark.parametrize("policy", ["first_come", "urgency_first"])
def test_tie_breaking(policy):
    buildings = {
        1: {"activity": "Eating", "result": "Error", "priority": "P2"},
        2: {"activity": "Eating", "result": "Error", "priority": "P2"}
    }

    waiting_alerts = [
        {"building": 2, "alert_seconds": 100},
        {"building": 1, "alert_seconds": 100}
    ]

    selected = choose_alert(waiting_alerts, buildings, policy)

    assert selected["building"] == 1


# Test 5: Response failure thresholds
@pytest.mark.parametrize("activity, result, minutes", [
    ("Cooking", "Error", 25),
    ("Eating", "Error", 35),
    ("Cleaning", "Error", 35),
    ("Cooking", "Review", 45)
])
@pytest.mark.parametrize("offset, expected", [
    (-1, False),
    (0, False),
    (1, True)
])
def test_response_threshold(activity, result, minutes, offset, expected):
    visit = {
        "activity": activity,
        "result": result,
        "alert_seconds": 100,
        "response_seconds": minutes * 60 + offset
    }

    score = score_visit(visit)

    assert score["late"] == expected
    assert score["target_seconds"] == minutes * 60


# Test 6: Calculate overall failure rate
def test_failure_rate():
    report = {
        "visit_order": [1, 2],
        "buildings": {
            1: {
                "activity": "Cooking",
                "result": "Error",
                "alert_seconds": 100,
                "response_seconds": 1500
            },
            2: {
                "activity": "Cooking",
                "result": "Error",
                "alert_seconds": 200,
                "response_seconds": 1501
            }
        }
    }

    results = score_report(report)

    assert results["groups"]["Total"]["visits"] == 2
    assert results["groups"]["Total"]["late"] == 1
    assert results["groups"]["Total"]["late_rate"] == 0.5


# Test 7: Simulation with no visits
def test_no_visits():
    report = {
        "buildings": {},
        "visit_order": []
    }

    results = score_report(report)

    assert results["groups"]["Total"]["visits"] == 0
    assert results["groups"]["Total"]["late"] == 0
    assert results["groups"]["Total"]["late_rate"] is None
