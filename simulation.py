# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 11/18/2026 
# Description: This program replays one sensor recording and simulates a caregiver responding to a test alert.

from Dataloader import load_events
from detector import detect_recording
from distance import NAMES, caregiver_house, travel_time, format_time


# can't accept building number more than 44
def simulate_response(events, recording, building):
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

    if status == "Error" or status == "Review":
        time_until_alert = result["alert_time"] - first_timestamp
        alert_seconds = time_until_alert.total_seconds()

# Caregiver takes around 30 seconds to leave the caregiver's house
        dispatch_delay_seconds = 30
        dispatch_seconds = alert_seconds + dispatch_delay_seconds

# Look up the time/duration from the caregiver's house to the building.
        travel_seconds = travel_time(caregiver_house, building)
        arrival_seconds = dispatch_seconds + travel_seconds

        result["alert_seconds"] = alert_seconds
        result["dispatch_seconds"] = dispatch_seconds
        result["arrival_seconds"] = arrival_seconds
        result["response_seconds"] = arrival_seconds - alert_seconds

    return result


def main():
 # test example
    building = 2
    recording = input("Enter a recording (press Enter for p17.t3.csv): ").strip()
    if recording == "":
        recording = "p17.t3.csv"

    # Load the CSVs file, then pass the combined table into the simulation.
    events = load_events()

    try:
        result = simulate_response(events, recording, building)
    except ValueError as error:
        print(error)
        return

    print(f"\nReplaying {recording} in {result['building']}")


    print(f"\nActivity: {result['activity']}")
    print(f"Detector result: {result['result']}")

    if "alert_seconds" in result:
        print("\nTime since recording started (min:sec)")
        print(f"  {format_time(round(result['alert_seconds']))}  Alert triggered")
        print(f"  {format_time(round(result['dispatch_seconds']))}  Caregiver dispatched")
        print(f"  {format_time(round(result['arrival_seconds']))}  Caregiver arrived")
        print(f"\nTime from alert to arrival: {format_time(round(result['response_seconds']))} (min:sec)")
    elif result["result"] == "Unknown":
        print("No detection rule for this activity. No caregiver dispatched.")
    else:
        print("No alert detected. No caregiver dispatched.")


if __name__ == "__main__":
    main()
