import re
import pandas as pd

from Dataloader import load_events


# ---------------------------------------------------------
# ACTIVITY MAP
# ---------------------------------------------------------

ACTIVITIES = {
    "t1": "Phone",
    "t2": "Handwashing",
    "t3": "Cooking",
    "t4": "Eating",
    "t5": "Cleaning",
}


# ---------------------------------------------------------
# SIMULATED DISPATCH POLICY
# ---------------------------------------------------------
# These priorities are chosen by the project team for the
# simulation. They are not labels proven by the dataset.

ACTIVITY_PRIORITY = {
    "Cooking": "P1",
    "Eating": "P2",
    "Cleaning": "P3",
}


# ---------------------------------------------------------
# HELPER: GET TASK NUMBER FROM FILE NAME
# ---------------------------------------------------------

def get_task_number(source_file):
    """
    Extract the task number from a filename.

    Examples:
        p01.t1.csv -> t1
        p01.t3.csv -> t3
        p17.t5.csv -> t5
    """

    match = re.search(r"\.(t[1-5])\.csv$", source_file)

    if match:
        return match.group(1)

    return None


# ---------------------------------------------------------
# COOKING RULE - t3
# ---------------------------------------------------------

def detect_cooking(recording):
    """
    Cooking rule.

    Use the FINAL numeric reading from sensor AD1-A.

        final reading < 2.92       -> Normal
        2.92 <= reading <= 2.98   -> Review
        final reading > 2.98      -> Error
    """

    cooking_events = recording[
        recording["sensor"] == "AD1-A"
    ].copy()

    # Convert the sensor messages to numeric values.
    values = pd.to_numeric(
        cooking_events["message"],
        errors="coerce"
    ).dropna()

    # If there is no usable AD1-A value,
    # we cannot confidently classify the recording.
    if values.empty:
        return "Review"

    # Use the final AD1-A reading in the recording.
    final_reading = values.iloc[-1]

    if final_reading < 2.92:
        return "Normal"

    if final_reading <= 2.98:
        return "Review"

    return "Error"


# ---------------------------------------------------------
# EATING RULE - t4
# ---------------------------------------------------------

def detect_eating(recording):
    """
    Eating rule.

    If there is at least one I06 event -> Normal
    If there is no I06 event           -> Error
    """

    medicine_events = recording[
        recording["sensor"] == "I06"
    ]

    if medicine_events.empty:
        return "Error"

    return "Normal"


# ---------------------------------------------------------
# CLEANING RULE - t5
# ---------------------------------------------------------

def detect_cleaning(recording):
    """
    Cleaning rule.

    Count events from AD1-B and AD1-C.

        0 readings     -> Error
        1-4 readings   -> Review
        5+ readings    -> Normal
    """

    water_events = recording[
        recording["sensor"].isin(
            ["AD1-B", "AD1-C"]
        )
    ]

    water_count = len(water_events)

    if water_count == 0:
        return "Error"

    if water_count <= 4:
        return "Review"

    return "Normal"


# ---------------------------------------------------------
# DETECT ONE COMPLETE RECORDING
# ---------------------------------------------------------

def detect_recording(recording):
    """
    Apply the supported rule for one complete task recording.

    Returns one summary row containing:
        recording
        activity
        result
        priority
        alert_time
    """

    # Make sure events are in chronological order.
    recording = recording.sort_values("timestamp").copy()

    # Every row in this group belongs to the same CSV.
    source_file = recording["source_file"].iloc[0]

    # Example: p17.t3.csv -> t3
    task_number = get_task_number(source_file)

    # Convert task number into activity name.
    activity = ACTIVITIES.get(
        task_number,
        "Unknown"
    )

    # -----------------------------------------------------
    # APPLY ACTIVITY RULE
    # -----------------------------------------------------

    # The available dataset/rules do not currently support
    # error detection for phone or handwashing.
    if task_number in ["t1", "t2"]:
        result = "Unknown"

    elif task_number == "t3":
        result = detect_cooking(recording)

    elif task_number == "t4":
        result = detect_eating(recording)

    elif task_number == "t5":
        result = detect_cleaning(recording)

    else:
        result = "Unknown"

    # -----------------------------------------------------
    # ASSIGN SIMULATED PRIORITY
    # -----------------------------------------------------

    # Only Error and Review create actionable alerts.
    if result in ["Error", "Review"]:
        priority = ACTIVITY_PRIORITY.get(
            activity
        )
    else:
        priority = None

    # -----------------------------------------------------
    # SIMULATED ALERT TIME
    # -----------------------------------------------------

    # These rules determine the result at the end of the
    # recording, so the final event time is used as the
    # simulated alert time.
    if result in ["Error", "Review"]:
        alert_time = recording["timestamp"].max()
    else:
        alert_time = pd.NaT

    # Return one summary row for this recording.
    return {
        "recording": source_file,
        "activity": activity,
        "result": result,
        "priority": priority,
        "alert_time": alert_time,
    }


# ---------------------------------------------------------
# MAIN
# ---------------------------------------------------------

def main():

    # Load the complete event dataset.
    events = load_events()

    # One output row will be created for every recording.
    summary_rows = []

    # Filenames are unique in this dataset, so source_file
    # is used as the recording identity.
    for source_file, recording in events.groupby(
        "source_file"
    ):
        row = detect_recording(recording)

        summary_rows.append(row)

    # Convert the list of summary rows into a DataFrame.
    summary = pd.DataFrame(summary_rows)

    # Sort results for easier inspection.
    summary = summary.sort_values(
        "recording"
    ).reset_index(drop=True)

    # -----------------------------------------------------
    # COMPLETE RECORDING SUMMARY
    # -----------------------------------------------------

    print("\nRecording summary:")
    print(summary.to_string(index=False))

    # -----------------------------------------------------
    # VERIFY COOKING EXAMPLES
    # -----------------------------------------------------

    cooking_check = summary[
        summary["recording"].isin(
            [
                "p01.t3.csv",
                "p17.t3.csv",
            ]
        )
    ]

    print("\nCooking verification:")
    print(cooking_check.to_string(index=False))

    # -----------------------------------------------------
    # RESULT COUNTS
    # -----------------------------------------------------

    print("\nResults by activity:")
    print(
        summary.groupby(
            ["activity", "result"]
        ).size()
    )

    # -----------------------------------------------------
    # ACTIONABLE ALERTS
    # -----------------------------------------------------

    alerts = summary[
        summary["result"].isin(
            ["Error", "Review"]
        )
    ].copy()

    # Convert priorities into numeric sort order.
    priority_order = {
        "P1": 1,
        "P2": 2,
        "P3": 3,
    }

    alerts["priority_rank"] = (
        alerts["priority"]
        .map(priority_order)
    )

    # Highest priority first.
    # For equal priority, earlier alert comes first.
    alerts = alerts.sort_values(
        [
            "priority_rank",
            "alert_time",
        ]
    )

    print("\nDispatch queue:")
    print(
        alerts[
            [
                "recording",
                "activity",
                "result",
                "priority",
                "alert_time",
            ]
        ].to_string(index=False)
    )


# ---------------------------------------------------------
# RUN SCRIPT
# ---------------------------------------------------------

if __name__ == "__main__":
    main()