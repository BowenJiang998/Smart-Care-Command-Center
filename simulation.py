# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 11/18/2026 
# Description: This program replays one sensor recording and simulates a carerobot responding to a test alert.

from collections import defaultdict
import math
from statistics import median

from Dataloader import load_events
from detector import detect_recording
from distance import NAMES
from carerobot_class import Carerobot
from datetime import date
from policy import POLICY_KEYS
from responseScoring import score_report


# can't accept building number more than 44
def replay_recording(events, recording, building, start_seconds):
    if building < 1 or building >= len(NAMES):
        raise ValueError(f"Choose a building from 1 to 44.")



# Check which rows came from the selected CSV file.
    matches = events["source_file"] == recording
    recording_events = events[matches]

    if len(recording_events) == 0:
        raise ValueError(f"No sensor events found for {recording}.")


#Sort， and keep the original row order when two events have the same timestamp
    replayed_events = recording_events.sort_values("timestamp", kind="stable").copy()

#get first row by position and keep the seconds fractional
    first_timestamp = replayed_events.iloc[0]["timestamp"]
    time_since_start = replayed_events["timestamp"] - first_timestamp
    replayed_events["elapsed_seconds"] = time_since_start.dt.total_seconds()



    # The detector checks all the events in this recording.
    result = detect_recording(replayed_events)
    result["building"] = NAMES[building]
    result["replayed_events"] = replayed_events


  # Only care for Error and Review and that sends the carerobot to the building.
    status = result["result"]
    result["start_seconds"] = start_seconds

    if status == "Error" or status == "Review":
        time_until_alert = result["alert_time"] - first_timestamp
        result["alert_seconds"] = start_seconds + time_until_alert.total_seconds()


    return result



# Replay one building's recording and calculate carerobot response times if an alert occurs.
def simulate_response(events, recording, building):
    result = replay_recording(events, recording, building, 0)

    if "alert_seconds" in result:
        carerobot = Carerobot()
        response = carerobot.respond_to_alert(building, result["alert_seconds"])
        result.update(response)

    return result

# The dashboard calls run_day() to simulate and score a day.
def recording_catalog(sensor_events):
# Detect each recording once. The assigned house and time change on each run.
    catalog = {}
    participants = defaultdict(dict)
    for name, rows in sensor_events.groupby("source_file"):
        participant, task, extension = name.rsplit(".", 2)

        start = rows["timestamp"].min()
        duration = (rows["timestamp"].max() - start).total_seconds()
        result = detect_recording(rows)
        alert_time = result.pop("alert_time")
        if result["result"] in ("Error", "Review"):
            result["alert_offset"] = (alert_time - start).total_seconds()
        result["latest_start"] = 86399 - math.ceil(duration)

        catalog[name] = result
        participants[participant][task] = name
    return catalog, participants

def dispatch_day(schedule, carerobot_count, policy):
    """Serve alerts in time order or urgency order with an independent fleet."""
    activities = {event_id: activity.copy() for event_id, activity in schedule.items()}
    fleet = [Carerobot() for _ in range(carerobot_count)]
    pending = [event_id for event_id, activity in activities.items() if "alert_seconds" in activity]
    order = []

# Urgency rule looks up the result by building. Give it the specific activity being ranked, including when two alerts share a house.
    def rank(event_id):
        activity = activities[event_id]
        building = activity["building"]
        return POLICY_KEYS[policy](activity, {building: activity}, robot.getCurrentBuilding()), event_id
    while pending:
        index = min(range(len(fleet)), key=lambda i: fleet[i].getAvailableSeconds())
        robot = fleet[index]
        earliest = min(activities[event_id]["alert_seconds"] for event_id in pending)
        decision = max(earliest, robot.getAvailableSeconds())
        waiting = [event_id for event_id in pending if activities[event_id]["alert_seconds"] <= decision]
        event_id = min(waiting, key=rank)
        pending.remove(event_id)

        visit = activities[event_id]
        visit["decision_seconds"] = decision
        visit["carerobot_number"] = index + 1
        visit["from_building"] = robot.getCurrentBuilding()
        visit.update(robot.respond_to_alert(visit["building"], visit["alert_seconds"]))
        visit["available_seconds"] = robot.getAvailableSeconds()
        order.append(event_id)

    # score_report looks up each entry in visit_order. Use occurrence IDs as
    # its lookup keys so every visit to the same physical house gets scored.
    scores = score_report({"buildings": activities, "visit_order": order})["groups"]
    visits = [activities[event_id] for event_id in order]
    times = [visit["response_seconds"] for visit in visits]
    metrics = {
        "visits": len(visits),
        "waited": sum(visit["decision_seconds"] > visit["alert_seconds"] for visit in visits),
        "median_response": median(times) if times else None,
        "longest_response": max(times, default=None),
        "travel_seconds": sum(visit["travel_seconds"] for visit in visits),
    }
    return {"activities": activities, "order": order, "scores": scores, "metrics": metrics}


def read_day():
    while True:
        user_input = input("Enter a simulation date (YYYY-MM-DD): ").strip()

        try:
            return date.fromisoformat(user_input)
        except ValueError:
            print("Enter a valid date, such as 2026-12-05.")


def main():
    from neighborhood_simulation_class import Simulation
    from route_map import show_robot_route

# Load the recordings once so repeating a day does not reload every CSV.
    simulation = Simulation(load_events())
    selected_day = read_day()

    while True:
        try:
            robot_count = int(input("Enter the number of robots: "))
            if robot_count >= 1:
                break
        except ValueError:
            pass
        print("Enter a whole number of 1 or more.")

# Remember how many times each date has been run during this session.
    day_runs = {}

    while True:
        run_number = day_runs.get(selected_day, 0) + 1
        day_runs[selected_day] = run_number
        seed = f"{selected_day.isoformat()}-run-{run_number}"

        report = simulation.run(
            seed=seed,
            robot_count=robot_count,
            policy="urgency_first"
        )

        print(f"\nDate: {selected_day} | Run: {run_number}")
        print(f"Total robot visits: {len(report['visit_order'])}")

        while True:
            choice = input(
                "\n[M] View a robot map"
                "\n[R] Repeat this day with a new scenario"
                "\n[N] Choose a new day"
                "\n[Q] Quit"
                "\nEnter your choice: "
            ).strip().upper()

            if choice == "M":
                try:
                    robot_number = int(input(f"Choose a robot (1-{robot_count}): "))
                    show_robot_route(report, robot_number)
                except ValueError:
                    print(f"Enter a whole number from 1 to {robot_count}.")

            elif choice == "R":
# Keep the date. The next run gets a new run number and seed.
                break

            elif choice == "N":
                selected_day = read_day()
                break

            elif choice == "Q":
                return

            else:
                print("Enter M, R, N, or Q.")


if __name__ == "__main__":
    main()