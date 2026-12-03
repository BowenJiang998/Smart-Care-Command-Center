# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 12/1/2026
# Description: This class tracks the caregiver's current location and calculates response times.


from distance import caregiver_house, travel_time


class Caregiver:
# The caregiver starts at home and is ready at the start of the simulation
    def __init__(self):
        self.__current_building = caregiver_house
        self.__available_seconds = 0

    def getCurrentBuilding(self):
        return self.__current_building

    def setCurrentBuilding(self, building):
        self.__current_building = building

    def getAvailableSeconds(self):
        return self.__available_seconds

    def setAvailableSeconds(self, seconds):
        self.__available_seconds = seconds

    def respond_to_alert(self, building, alert_seconds, delay_seconds=30):
# Preparation starts once the alert happened and the caregiver is free
        start_seconds = max(alert_seconds, self.getAvailableSeconds())
        dispatch_seconds = start_seconds + delay_seconds

# Travel starts from the building where the caregiver finished the last trip
        travel_seconds = travel_time(self.getCurrentBuilding(), building)
        arrival_seconds = dispatch_seconds + travel_seconds

# The caregiver spends 3 minutes to check if everything is ok so he can be ready to move to next house.
        check_seconds = 180
        self.setCurrentBuilding(building)
        self.setAvailableSeconds(arrival_seconds + check_seconds)

        return {
            "alert_seconds": alert_seconds,
            "dispatch_seconds": dispatch_seconds,
            "travel_seconds": travel_seconds,
            "arrival_seconds": arrival_seconds,
            "response_seconds": arrival_seconds - alert_seconds,
        }