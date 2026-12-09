# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 12/1/2026
# Description: This class tracks the carerobot's current location and calculates response times.


from distance import carerobot_house
from route_map import travel_time

class Carerobot:
    """
    One care robot in the simulated fleet.
    Each robot remembers which location it is at and the time of day
    """
# The carerobot starts at home and is ready at the start of the simulation
    def __init__(self):
        """Create a robot that starts at the base and is available from second 0."""
        self.__current_building = carerobot_house
        self.__available_seconds = 0

    def getCurrentBuilding(self):
        """Return the location number """
        return self.__current_building

    def setCurrentBuilding(self, building):
        """Move the robot to a location number"""
        self.__current_building = building

    def getAvailableSeconds(self):
        """Return the time of day"""
        return self.__available_seconds

    def setAvailableSeconds(self, seconds):
        """Set the time of day"""
        self.__available_seconds = seconds

    def respond_to_alert(self, building, alert_seconds, delay_seconds=30):
        """
        Send the robot to an alert

        Args:
            building: Location number of the building that raised the alert
            alert_seconds: Time of day, when the alert was raised
            delay_seconds: Preparation time before the robot leaves

        Returns:
            A dictionary with the alert, dispatch and arrival.
            The travel time, and the response time
        """
# Preparation starts once the alert happened and the carerobot is free
        start_seconds = max(alert_seconds, self.getAvailableSeconds())
        dispatch_seconds = start_seconds + delay_seconds

# Travel starts from the building where the carerobot finished the last trip
        travel_seconds = travel_time(self.getCurrentBuilding(), building)
        arrival_seconds = dispatch_seconds + travel_seconds

# The carerobot spends 3 minutes to check if everything is ok so he can be ready to move to next house.
        check_seconds = 120
        self.setCurrentBuilding(building)
        self.setAvailableSeconds(arrival_seconds + check_seconds)

        return {
            "alert_seconds": alert_seconds,
            "dispatch_seconds": dispatch_seconds,
            "travel_seconds": travel_seconds,
            "arrival_seconds": arrival_seconds,
            "response_seconds": arrival_seconds - alert_seconds,
        }
