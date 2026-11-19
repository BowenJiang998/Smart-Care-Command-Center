# Smart Care Command Center

This is a Python app that uses smart-home sensor data to test different policy (priority queue) methods to simulate caregivers responding to alerts and generate a report to compare and contrast.  


# Things that need to be installed first 
- **Dash** runs the web dashboard.
- **pandas** reads the CSV files and processes the sensor events.

- Open a terminal in the project folder and run:

```bash
python -m pip install "dash>=3" "pandas>=2"
```

Then run app.py and click the link it shows 

- # How the website works currently
1. Enter a number for the **Scenario seed** field and press **Enter**. The app assigns one sensor recording to each of the 44 resident buildings.
2. Select **Building number**. 
3. Expand **View sensor events** to see the readings in the recording. The timeline shows when the alert was triggered, when the caregiver left, and when the caregiver arrived.
4. Click **Refresh scenario** to generate the next set of assignments using the same seed. Click **Restart sequence** to return to Scenario 1. Switching buildings lets you explore the current scenario.
5. Use **Travel Time Lookup** to check the walking time between any two locations.

- # Things still need to be implemented
  For now, if the sensor detects an unknown, I have not assigned an action yet, so a caregiver would not be assigned.
  Ideally, the priority should be error >> review (the detector found a recording that needs a closer look) >> Unknown (The data doesn’t let the detector decide whether the activity was normal or an error) >> Normal

  Currently, the user needs to select a building, but for the final submission, the user only needs to choose a number for the random seed and the policy they want to use. 
