# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 12/1/2026
# Description: This class assigns recordings to 44 resident buildings and sends carerobots to alerts in time order.

import random
import math
from carerobot_class import Carerobot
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

    def run(self, seed, carerobot_count=1):
        if not isinstance(carerobot_count, int) or carerobot_count < 1:
            raise ValueError("Enter a positive whole number of carerobots.")

# Building 0 is the carerobot's base. buildings 1 - 44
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
# Find how long this building's recording lasts.
            timestamps = self.__events.loc[
                self.__events["source_file"] == recording, "timestamp"
            ]
            duration_seconds = math.ceil((timestamps.max() - timestamps.min()).total_seconds())

# Pick a start time that lets the recording finish by 23:59:59.
            last_second_of_day = 24 * 60 * 60 - 1
            latest_start = last_second_of_day - duration_seconds

            if latest_start < 0:
                raise ValueError(f"{recording} is too long to fit in one simulation day.")

            start_seconds = generator.randint(0, latest_start)
            result = replay_recording(self.__events, recording, building, start_seconds)
            buildings[building] = result

# Only Error and Review results have an alert time.
            if "alert_seconds" in result:
                alerts.append((result["alert_seconds"], building))

# Each carerobot tracks their own location and when they are free again.
        carerobots = [Carerobot() for _ in range(carerobot_count)]

# Earliest alert first. If two times match, the lower building number goes first.
        alerts.sort()
        visit_order = []

        for alert_seconds, building in alerts:
# Pick the carerobot who becomes free first.
            carerobot = min(carerobots, key=Carerobot.getAvailableSeconds)

# Save the starting building
            visit = buildings[building]
            visit["from_building"] = carerobot.getCurrentBuilding()
            visit["carerobot_number"] = carerobots.index(carerobot) + 1

            response = carerobot.respond_to_alert(building, alert_seconds)
            visit.update(response)
            visit["available_seconds"] = carerobot.getAvailableSeconds()
            visit_order.append(building)

        report = {
            "buildings": buildings,
            "visit_order": visit_order,
            "carerobot_count": carerobot_count,
        }
        self.setReport(report)
        return report