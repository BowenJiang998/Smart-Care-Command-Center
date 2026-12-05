# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 11/18/2026 
# Description: This program replays one sensor recording and simulates a carerobot responding to a test alert.

from Dataloader import load_events
from detector import detect_recording
from distance import NAMES, carerobot_house, travel_time, format_time
from carerobot_class import Carerobot
from datetime import date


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