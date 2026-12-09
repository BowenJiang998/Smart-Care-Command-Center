# Smart Care Command Center

A Python program that simulates care robots responding to alerts in a fictional neighborhood of 44 homes. It reads real sensor recordings from the CASAS ADL dataset, detects which daily activities went wrong, sends robots to those homes, and compares four ways of deciding which alert a robot handles next.

## Install and run

Requires **Python 3.12 or newer**. From the project folder:

```bash
python3 -m pip install "dash>=3" "pandas>=2" networkx pytest
python3 app.py
```

Then open the address shown in the terminal (usually http://127.0.0.1:8050) in a web browser. On Windows, use `python` instead of `python3`.

In PyCharm: open `app.py` and choose **Run 'app'**, then click the address in the Run panel.

The dataset is already included in the `dataset/` folder. Loading it takes a few seconds when the app starts.

## How to use the app

1. **Choose the scenario** at the top:
   - **Scenario date**: each date gives a different set of residents and activities.
   - **Care robots**: how many robots are available (1 to 44).
   - **Demand**: Normal spreads the day's activities over 24 hours, High squeezes them into 8 hours, and Peak into 4 hours.
2. Click **Run scenario**. Click **New scenario, same settings** for another random day with the same settings.
3. **View policy** chooses which dispatch policy is shown on the map and in the tables.
4. **Watch the day play back**:
   - **Play / Pause** starts and stops the animation, and **Reset** goes back to midnight.
   - **Next event** jumps to the next alert, departure or arrival.
   - **Speed** sets how fast simulated time passes, and the **slider** jumps to any time of day.
5. **Read the results**:
   - The **map** shows robots walking between homes. Homes with an alert get an orange ring and a priority label (P1, P2, P3).
   - **At this playback time** lists alerts that are waiting or in progress.
   - **Fleet status** shows what each robot is doing.
   - **Click any home on the map** (or choose one in the Building dropdown) to see its activities in the **Building inspector**.
   - **Completed-run policy comparison** compares all four policies for the whole day.
   - **All visits in dispatch order** lists every robot visit.
   - **Download displayed run** saves the results as a JSON file.

To compare staffing, run the same date with a different number of robots.

## How the simulation works

- **Residents:** each of the 44 homes gets one participant from the dataset, who does 3 to 10 activities during the day.
- **Detection:** each recording is checked and marked Normal, Review, Error or Unknown:
  - **Cooking:** uses the final AD1-A reading. Below 2.92 is Normal, 2.92 to 2.98 is Review, and above 2.98 is Error.
  - **Eating:** Normal if sensor I06 fires, Error if it does not.
  - **Cleaning:** counts AD1-B and AD1-C water readings. 0 is Error, 1 to 4 is Review, and 5 or more is Normal.
  - **Phone and handwashing:** Unknown (no reliable rule), so no robot is sent.
- **Priority:** Cooking is P1, Eating is P2 and Cleaning is P3.
- **Dispatch policies:** when a robot becomes free, it takes a waiting alert chosen by one of these policies:
  - **First come:** the earliest alert.
  - **Urgency first:** cooking errors, then other errors, then reviews.
  - **Closest first:** the alert the robot can reach fastest.
  - **Deadline first:** the alert whose response deadline comes soonest.
- **Robots:** a robot leaves 30 seconds after it is assigned, walks the shortest road route at 1.605 m/s, and spends 2 minutes at the home before it is free again.
- **Late arrivals:** a visit is late if the robot arrives more than 25 minutes after a cooking error, 35 minutes after any other error, or 45 minutes after a review.

The neighborhood layout, distances, walking speed and delays are simulation assumptions, not data from the dataset.

## Run the tests

```bash
python3 -m pytest test.py
```

The tests check demand compression, dispatch policy choices, tie-breaking, the late-arrival thresholds and the failure-rate calculation.

## Detector and dispatch behavior

- Cooking uses the final AD1-A reading: below 2.92 is Normal, 2.92–2.98 is Review, and above 2.98 is Error.
- Eating uses whether an I06 event appears in the recording.
- Cleaning uses the count of AD1-B and AD1-C water readings: 0 is Error, 1–4 is Review, and 5 or more is Normal.
- Phone and handwashing return Unknown because the recordings do not support a reliable error rule.

The current code assigns priority by activity: Cooking P1, Eating P2, and Cleaning P3. The proposed status order—Error, then Review, then Unknown, then Normal—is **not implemented yet**. Unknown currently stays visible and does not dispatch a caregiver.

## Project files

| File | Purpose |
|---|---|
| `app.py` | The web GUI (start the program here) |
| `playback.py`, `gui_style.py`, `frontend_adapter.py` | GUI helpers: map drawing, page style, and preparing results for display |
| `neighborhood_simulation_class.py` | `DailySimulation` class: builds each day's schedule and runs all four policies |
| `carerobot_class.py` | `Carerobot` class: tracks one robot's location and when it is free |
| `simulation.py` | Detects every recording and dispatches robots for a day |
| `detector.py` | Rules that mark each recording Normal, Review, Error or Unknown |
| `Dataloader.py` | Reads the CSV files with pandas |
| `policy.py` | The four dispatch policies |
| `responseScoring.py` | Late-arrival targets and failure rates |
| `peakdemand.py` | High and Peak demand time compression |
| `route_map.py`, `distance.py` | Road network (networkx), locations and travel times |
| `test.py` | pytest tests |

The GUI files (`app.py`, `playback.py`, `gui_style.py` and `frontend_adapter.py`) were built with AI assistance.
