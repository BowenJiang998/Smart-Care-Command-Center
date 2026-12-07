# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 12/1/2026
# Description: This class assigns recordings to 44 resident buildings and sends carerobots to alerts in time order.

import random
import math
from datetime import date

from Dataloader import load_events
from carerobot_class import Carerobot
from distance import NAMES
from peakdemand import apply_demand
from simulation import replay_recording, recording_catalog, dispatch_day
from policy import POLICY_KEYS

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

class DailySimulation:
    def __init__(self):
        self.events = load_events()
        self.catalog, self.participants = recording_catalog(self.events)

    def recording_rows(self, recording):
        rows = self.events.loc[self.events["source_file"] == recording]
        return rows.sort_values("timestamp", kind="stable")

    def schedule_day(self, seed):
# each house one participant and a random number of daily activities
        rng = random.Random(seed)
        houses = len(NAMES) - 1
        complete = sorted(person for person, tasks in self.participants.items() if len(tasks) == 5)
        if len(complete) < houses:
            raise ValueError(f"Need {houses} participants with five distinct tasks each.")
        residents = rng.sample(complete, houses)

        activities = {}
        for building, resident in enumerate(residents, start=1):
            recordings = sorted(self.participants[resident].values())
# Pick a separate count for each building, including both endpoints.
            activity_count = rng.randint(3, 10)
            for occurrence in range(1, activity_count + 1):
# A resident can repeat a task. Give every event its own ID
                event_id = f"B{building:02d}-{occurrence:02d}"
                name = rng.choice(recordings)
                activity = self.catalog[name].copy()
                activity["building"] = building
                activity["start_seconds"] = rng.randint(0, activity.pop("latest_start"))
                if "alert_offset" in activity:
                    activity["alert_seconds"] = activity["start_seconds"] + activity.pop("alert_offset")
                activities[event_id] = activity
        return activities

    def run_day(self, chosen_day, robot_count, demand_level, previous=None, repeat=False):
        if repeat:
            chosen_day = previous["day"]
            robot_count = previous["robot_count"]

        day = date.fromisoformat(chosen_day).isoformat()
        counts = dict(previous["counts"]) if previous else {}
        if previous and day == previous["day"] and not repeat:
# Keep the same recordings when comparing robot counts or demand levels.
            number = previous["number"]
        else:
            number = counts.get(day, 0) + 1

        schedule = self.schedule_day(f"{day}-run-{number}")
        schedule = apply_demand(schedule, demand_level)
        reports = {policy: dispatch_day(schedule, robot_count, policy) for policy in POLICY_KEYS}
        counts[day] = number
        return {
            "day": day,
            "number": number,
            "counts": counts,
            "robot_count": robot_count,
            "demand_level": demand_level,
            "activity_count": len(schedule),
            "reports": reports,
        }
