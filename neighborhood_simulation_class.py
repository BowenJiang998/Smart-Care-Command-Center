# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 12/3/2026
# Description: This class assigns recordings to 44 resident buildings and dispatches caregivers using a selectable waiting-queue policy.

import random

from caregiver_class import Caregiver
from distance import NAMES
from simulation import replay_recording


# Convert the detector's simulated activity priorities into sortable numbers.
PRIORITY_RANK = {
    "P1": 1,
    "P2": 2,
    "P3": 3,
}


class Simulation:
    def __init__(self, events):
        # Store the sensor events loaded from the CSV files.
        self.__events = events
        self.__report = {}

    def getReport(self):
        return self.__report

    def setReport(self, report):
        self.__report = report

    @staticmethod
    def _first_come_key(alert, buildings):
        """
        Policy A: first come, first served.

        Choose the waiting alert with the earliest alert time.
        Break an exact tie with the lower building number.
        """
        return (
            alert["alert_seconds"],
            alert["building"],
        )

    @staticmethod
    def _urgency_first_key(alert, buildings):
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

    def _choose_alert(self, waiting_alerts, buildings, policy):
        """Choose one alert from the current waiting queue."""
        if policy == "first_come":
            return min(
                waiting_alerts,
                key=lambda alert: self._first_come_key(alert, buildings),
            )

        if policy == "urgency_first":
            return min(
                waiting_alerts,
                key=lambda alert: self._urgency_first_key(alert, buildings),
            )

        raise ValueError(
            "Unknown policy. Use 'first_come' or 'urgency_first'."
        )

    def run(self, seed, caregiver_count=1, policy="first_come"):
        """
        Run one seeded 44-building scenario.

        Parameters
        ----------
        seed : int
            Controls recording assignments and recording start offsets.
        caregiver_count : int
            Number of simulated caregivers.
        policy : str
            'first_come' (Policy A) or 'urgency_first' (Policy B).
        """
        if not isinstance(caregiver_count, int) or caregiver_count < 1:
            raise ValueError("Enter a positive whole number of caregivers.")

        if policy not in {"first_come", "urgency_first"}:
            raise ValueError(
                "Unknown policy. Use 'first_come' or 'urgency_first'."
            )

        # Building 0 is the caregiver house. Buildings 1-44 are residents.
        number_of_buildings = len(NAMES) - 1
        recordings = sorted(self.__events["source_file"].unique())

        if len(recordings) < number_of_buildings:
            raise ValueError(f"Need {number_of_buildings} different recordings.")

        # The same seed recreates the same recording assignments and start offsets.
        generator = random.Random(seed)
        assigned_recordings = generator.sample(recordings, number_of_buildings)

        buildings = {}
        pending_alerts = []

        for index, recording in enumerate(assigned_recordings):
            building = index + 1

            # Each building starts within the first 10 minutes of the simulation.
            start_seconds = generator.randint(0, 600)

            result = replay_recording(
                self.__events,
                recording,
                building,
                start_seconds,
            )
            buildings[building] = result

            # Only Error and Review results produce alerts.
            if "alert_seconds" in result:
                pending_alerts.append(
                    {
                        "alert_seconds": result["alert_seconds"],
                        "building": building,
                    }
                )

        # Keep future alerts ordered so they can be moved into the waiting queue
        # as soon as their alert time is reached.
        pending_alerts.sort(
            key=lambda alert: (
                alert["alert_seconds"],
                alert["building"],
            )
        )

        # Each caregiver tracks their own location and next available time.
        caregivers = [Caregiver() for _ in range(caregiver_count)]

        waiting_alerts = []
        visit_order = []
        current_seconds = 0

        # Continue until every alert has been assigned and served.
        while pending_alerts or waiting_alerts:
            # If alerts are already waiting, the next useful event is the next
            # caregiver becoming available. If no alerts are waiting, advance to
            # the next alert time.
            if waiting_alerts:
                next_caregiver_time = min(
                    caregiver.getAvailableSeconds()
                    for caregiver in caregivers
                )
                current_seconds = max(current_seconds, next_caregiver_time)
            else:
                current_seconds = max(
                    current_seconds,
                    pending_alerts[0]["alert_seconds"],
                )

            # Add every alert that has arrived by the decision time.
            while (
                pending_alerts
                and pending_alerts[0]["alert_seconds"] <= current_seconds
            ):
                waiting_alerts.append(pending_alerts.pop(0))

            # Find all caregivers who are free at this decision time.
            free_caregivers = []
            for caregiver_number, caregiver in enumerate(caregivers, start=1):
                if caregiver.getAvailableSeconds() <= current_seconds:
                    free_caregivers.append((caregiver_number, caregiver))

            # If nobody is free yet, advance to the next caregiver availability.
            if waiting_alerts and not free_caregivers:
                current_seconds = min(
                    caregiver.getAvailableSeconds()
                    for caregiver in caregivers
                )
                continue

            # Caregiver assignment order:
            # longest available first, then lower caregiver number.
            free_caregivers.sort(
                key=lambda item: (
                    item[1].getAvailableSeconds(),
                    item[0],
                )
            )

            # Assign one visit at a time. Removing the chosen alert before the
            # next caregiver is assigned guarantees distinct visits.
            for caregiver_number, caregiver in free_caregivers:
                if not waiting_alerts:
                    break

                chosen_alert = self._choose_alert(
                    waiting_alerts,
                    buildings,
                    policy,
                )
                waiting_alerts.remove(chosen_alert)

                building = chosen_alert["building"]
                alert_seconds = chosen_alert["alert_seconds"]
                visit = buildings[building]

                # Save information needed to reproduce the dispatch decision.
                visit["decision_seconds"] = current_seconds
                visit["from_building"] = caregiver.getCurrentBuilding()
                visit["caregiver_number"] = caregiver_number

                response = caregiver.respond_to_alert(
                    building,
                    alert_seconds,
                )
                visit.update(response)
                visit["available_seconds"] = caregiver.getAvailableSeconds()

                visit_order.append(building)

            # If the queue became empty, the loop will advance to the next alert.
            # If alerts remain, it will advance to the next caregiver availability.

        report = {
            "seed": seed,
            "policy": policy,
            "buildings": buildings,
            "visit_order": visit_order,
            "caregiver_count": caregiver_count,
        }

        self.setReport(report)
        return report
