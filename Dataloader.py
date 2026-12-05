# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 11/18/2026
# Description: This file reads the sensor CSV files, combines their events into one table, and creates a timestamp for each event.

import pandas as pd
from pathlib import Path


def load_events(data_folder=None):
    """
    Load all ADL CSV files from the error and normal folders,
    combine them into one DataFrame, remove experimenter events,
    and create a usable timestamp column.
    """

    # If no folder is provided, look for a Dataset folder in same project directory as this Python file.
    if data_folder is None:
        data_folder = Path(__file__).resolve().parent / "dataset"
    else:
        # Convert any provided path string into a Path object.
        data_folder = Path(data_folder)

    # Define the two folders containing the CSV files.
    error_folder = data_folder / "adl_error"
    normal_folder = data_folder / "adl_noerror"

    # Check that both expected folders actually exist.
    # This prevents glob() from silently returning an empty list.
    for folder in [error_folder, normal_folder]:
        if not folder.exists():
            raise FileNotFoundError(f"Folder not found: {folder}")

        if not folder.is_dir():
            raise NotADirectoryError(f"Expected a folder: {folder}")

    # Find every CSV directly inside each folder.
    error_files = list(error_folder.glob("*.csv"))
    normal_files = list(normal_folder.glob("*.csv"))

    # Make sure both folders actually contain CSV files.
    if not error_files:
        raise FileNotFoundError(f"No CSV files found in: {error_folder}")

    if not normal_files:
        raise FileNotFoundError(f"No CSV files found in: {normal_folder}")

    # Join the two lists of file paths.
    # This does not read the files yet.
    all_files = error_files + normal_files

    # This list will hold each loaded CSV as a DataFrame.
    tables = []

    # Read every CSV file one at a time.
    for file_path in all_files:
        table = pd.read_csv(file_path)

        # Preserve the original filename for later evaluation
        # and tracing rows back to their source.
        table["source_file"] = file_path.name

        # Preserve which dataset folder the row came from.
        # Example: adl_error or adl_noerror.
        # Keep this for evaluation only, not detector input.
        table["source_folder"] = file_path.parent.name

        # Add the loaded DataFrame to the list.
        tables.append(table)

    # Combine all loaded CSV DataFrames into one DataFrame.
    # ignore_index=True creates one fresh row index.
    events = pd.concat(tables, ignore_index=True)

    # Remove experimenter-generated events.
    # Other message values such as ON, OFF, OPEN, CLOSE,
    # ABSENT, and numeric values are left unchanged.
    events = events[events["sensor"] != "E01"].copy()

    # Combine the separate date and time columns into one
    # timestamp string for each event.
    timestamp_text = (
        events["date"].astype(str)
        + " "
        + events["time"].astype(str)
    )

    # Convert the timestamp text into actual pandas datetime values.
    # format="mixed" supports times both with and without
    # fractional seconds.
    events["timestamp"] = pd.to_datetime(
        timestamp_text,
        format="mixed",
        errors="raise"
    )

    # Reset the index after filtering out E01 rows.
    events = events.reset_index(drop=True)

    # Return the complete dataset, including source metadata
    # that can be used later for evaluation.
    return events


if __name__ == "__main__":
    # Load the full dataset when this file is run directly.
    events = load_events()

    # Basic checks to confirm the loader worked.
    print("Events shape:", events.shape)
    print(events.head())

    # Create a detector-facing version of the data.
    # Source metadata is intentionally excluded so the detector
    # cannot use the known error/normal folder as an input feature.
    detector_events = events.drop(
        columns=["source_file", "source_folder"]
    )

    print("Detector input shape:", detector_events.shape)
