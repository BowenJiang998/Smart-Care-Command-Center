# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 11/18/2026 
# Description: This program replays one sensor recording and simulates a caregiver responding to a test alert.

from Dataloader import load_events
from detector import detect_recording
from distance import NAMES, caregiver_house, travel_time, format_time
from caregiver_class import Caregiver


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


  # Only care for Error and Review and that sends the caregiver to the building.
    status = result["result"]
    result["start_seconds"] = start_seconds

    if status == "Error" or status == "Review":
        time_until_alert = result["alert_time"] - first_timestamp
        result["alert_seconds"] = start_seconds + time_until_alert.total_seconds()


    return result



# Replay one building's recording and calculate caregiver response times if an alert occurs.
def simulate_response(events, recording, building):
    result = replay_recording(events, recording, building, 0)

    if "alert_seconds" in result:
        caregiver = Caregiver()
        response = caregiver.respond_to_alert(building, result["alert_seconds"])
        result.update(response)

    return result

def main():
    from neighborhood_simulation_class import Simulation



    # ask user for input or have default values
    try:
         seed = int(input("Enter a seed (press Enter for 100): ").strip() )
         count = int(input("Number of caregivers (press Enter for 1): ").strip() )

         simulation = Simulation(load_events())
         report = simulation.run(seed, caregiver_count=count)
    except ValueError:
         print("error")
         return

    buildings = report["buildings"]
    visits = report["visit_order"]
    print(f"\n{len(buildings)} buildings checked, {len(visits)} visits needed.")

    for building in visits:
         result = buildings[building]
         response_time = format_time(round(result["response_seconds"]))
         print(f"{result['building']} | Caregiver {result['caregiver_number']} | "
               f"Response time: {response_time} (min:sec)")


if __name__ == "__main__":
    main()