# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 11/18/2026
# Description: This file will be to make the Peak Demand functionality by shrinking the scheduling window to create more activities.

DEMAND_HOURS = {
    "normal": 24,
    "high": 8,
    "peak": 4
}

#This creates the compression function
def adjust_start_time(start_seconds, demand_level):
    hours = DEMAND_HOURS[demand_level]

    compression_factor = hours / 24

    new_start = start_seconds * compression_factor

    return new_start
#This Tests it independently
if __name__ == "__main__":
    print(adjust_start_time(43200, "normal"))
    print(adjust_start_time(43200, "high"))
    print(adjust_start_time(43200, "peak"))

#This creates the apply demand function
def apply_demand(schedule, demand_level):
    adjusted_schedule = {}

    for event_id, activity in schedule.items():
        new_activity = activity.copy()

        original_start = activity["start_seconds"]

        new_start = adjust_start_time(
            original_start, demand_level
        )

        new_activity["start_seconds"] = new_start

        if "alert_seconds" in activity:
            delay = activity["alert_seconds"] - original_start
            new_activity["alert_seconds"] = new_start + delay

        adjusted_schedule[event_id] = new_activity

    return adjusted_schedule