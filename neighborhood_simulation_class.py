# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 12/1/2026
# Description: This class assigns recordings to 44 resident buildings and sends carerobots to alerts in time order.
import random
from datetime import date

from Dataloader import load_events
from distance import NAMES
from peakdemand import apply_demand
from simulation import recording_catalog, dispatch_day
from policy import POLICY_KEYS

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
