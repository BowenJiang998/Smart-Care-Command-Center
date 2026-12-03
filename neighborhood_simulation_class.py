# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 12/1/2026
# Description: This class assigns recordings to 44 resident buildings and sends caregivers to alerts in time order.

import random

from caregiver_class import Caregiver
from distance import NAMES
from simulation import replay_recording


# Store the sensor events loaded from the CSV files.
class Simulation:
    def __init__(self, events):

        self.__events = events
        self.__report = {}

    def getReport(self):
        return self.__report

    def setReport(self, report):
        self.__report = report

    def run(self, seed, caregiver_count=1):
        if not isinstance(caregiver_count, int) or caregiver_count < 1:
            raise ValueError("Enter a positive whole number of caregivers.")

# Building 0 is the caregiver's house. buildings 1 - 44
        number_of_buildings = len(NAMES) - 1
        recordings = sorted(self.__events["source_file"].unique())

        if len(recordings) < number_of_buildings:
            raise ValueError(f"Need {number_of_buildings} different recordings.")

# The same seed gives each building the same recording and start time.
        generator = random.Random(seed)
        assigned_recordings = generator.sample(recordings, number_of_buildings)

        buildings = {}
        alerts = []

        for index in range(len(assigned_recordings)):
            recording = assigned_recordings[index]
            building = index + 1
# Each building will start within the first 10 minutes of the simulation.
            start_seconds = generator.randint(0, 600)
            result = replay_recording(self.__events, recording, building, start_seconds)
            buildings[building] = result

# Only Error and Review results have an alert time.
            if "alert_seconds" in result:
                alerts.append((result["alert_seconds"], building))

# Each caregiver tracks their own location and when they are free again.
        caregivers = [Caregiver() for _ in range(caregiver_count)]

# Earliest alert first. If two times match, the lower building number goes first.
        alerts.sort()
        visit_order = []

        for alert_seconds, building in alerts:
# Pick the caregiver who becomes free first.
            caregiver = min(caregivers, key=Caregiver.getAvailableSeconds)

# Save the starting building
            visit = buildings[building]
            visit["from_building"] = caregiver.getCurrentBuilding()
            visit["caregiver_number"] = caregivers.index(caregiver) + 1

            response = caregiver.respond_to_alert(building, alert_seconds)
            visit.update(response)
            visit["available_seconds"] = caregiver.getAvailableSeconds()
            visit_order.append(building)

        report = {
            "buildings": buildings,
            "visit_order": visit_order,
            "caregiver_count": caregiver_count,
        }
        self.setReport(report)
        return report