# Smart Care Command Center

A course-project prototype that uses CASAS ADL sensor recordings to demonstrate activity classification and a simulated caregiver response across a fictional 44-building community.

## Run the app

Requires Python 3.12 or newer, Dash, and pandas. From the repository folder:

```bash
python3 -m pip install "dash>=3" "pandas>=2"
python3 app.py
```

In PyCharm, select the project’s Python interpreter, open `app.py`, and choose **Run 'app'**. The app displays a local address in the Run panel. The dataset is included under `dataset/`.

## What the current demo does

1. Enter a whole-number scenario seed. The app uses it to assign 44 distinct recordings from the 220 task files to 44 fictional buildings.
2. Select a building to view its assigned recording, detector result, and sensor events.
3. For an Error or Review result, the app shows a simulated alert, dispatch, and arrival time.
4. Use **Travel Time Lookup** to check a separate, manual route between two locations.

Each building currently receives **one task recording**, not all five tasks for one resident. The app simulates one caregiver responding to the selected building; it does not yet manage a shared queue of simultaneous alerts.

## Detector and dispatch behavior

- Cooking uses the final AD1-A reading: below 2.92 is Normal, 2.92–2.98 is Review, and above 2.98 is Error.
- Eating uses whether an I06 event appears in the recording.
- Cleaning uses the count of AD1-B and AD1-C water readings: 0 is Error, 1–4 is Review, and 5 or more is Normal.
- Phone and handwashing return Unknown because the recordings do not support a reliable error rule.

The current code assigns priority by activity: Cooking P1, Eating P2, and Cleaning P3. The proposed status order—Error, then Review, then Unknown, then Normal—is **not implemented yet**. Unknown currently stays visible and does not dispatch a caregiver.

## Simulation assumptions and limitations

Building locations are fictional. The circular layout, travel distances, walking speed, and 30-second caregiver departure delay are simulation assumptions, not facts from the dataset. Detector cutoffs are prototype rules evaluated on these same recordings; they have not been validated on separate data. The current app does not compare caregiver staffing levels or policies, combine several residents' alerts into one dispatch queue, or evaluate when a response becomes a failure.

## Planned work

- Assign all five task recordings to each simulated resident.
- Build a shared alert queue and compare one-caregiver and three-caregiver scenarios.
- Implement and compare dispatch policies, then report response delays and the chosen failure threshold.

## AREAS

Daily activities:	Each building gets a participant; 3–10 activities are sampled from that participant’s five recordings. All five aren’t guaranteed to occur.
Queue:           	Waiting alerts are selected when a robot becomes available.
Policies:       	First come, urgency first, closest first, and earliest deadline.
Fleet	:           Multiple robots track their locations and availability. You can change robot count for comparison.
Demand:          	Compresses activity start times to create higher demand; doesn’t add more activities.
Results:        	Policy comparison includes median/longest response, total travel, and late-arrival rates.
Frontend:       	Static trip-by-trip route maps and tables; no moving characters yet.

