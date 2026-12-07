# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 12/6/2026
# Description: Builds the neighborhood road network with NetworkX, finds the shortest route between two locations, and displays the buildings visited by one care robot during a run.

import math
import networkx as nx

from distance import METERS, Positions, carerobot_house, speed



ROADS = nx.Graph()

# Streets around the circle where each location connects to the next one.
for building in range(len(Positions)):
    next_building = (building + 1) % len(Positions)
    ROADS.add_edge(building, next_building, meters=METERS[building][next_building])

#  Shortcut paths straight across the middle of the neighborhood.

SHORTCUTS = [(0, 22), (11, 34), (6, 28), (17, 39)]
for a, b in SHORTCUTS:
    ROADS.add_edge(a, b, meters=round(math.dist(Positions[a], Positions[b])))


def road_path(start, end):
# List of locations the robot walks through
    return nx.shortest_path(ROADS, start, end, weight="meters")


def road_meters(start, end):
 # Length of the shortest road route in meters
    return nx.shortest_path_length(ROADS, start, end, weight="meters")


def travel_time(start, end):
 # Walking time in whole seconds along the shortest road route
    return round(road_meters(start, end) / speed)



def show_robot_route(report, robot_number):
    import matplotlib.pyplot as plt

    robot_count = report["carerobot_count"]
    if not 1 <= robot_number <= robot_count:
        raise ValueError(f"Choose a robot from 1 to {robot_count}.")

    labels = {carerobot_house: "Base"}
    route_edges = []
    stop_number = 0

#  visits from all robots in dispatch order.
    for building in report["visit_order"]:
        visit = report["buildings"][building]

        if visit["carerobot_number"] != robot_number:
            continue

        stop_number += 1

# Follow the shortest road from the building where this trip started.
        path = road_path(visit["from_building"], building)
        route_edges.extend(zip(path, path[1:]))
        labels[building] = f"Stop {stop_number}\nBldg {building}"

    fig, ax = plt.subplots(figsize=(9, 7))

# Draw every road and location in light grey.
    nx.draw_networkx(ROADS, pos=Positions, ax=ax, with_labels=False,
                     node_size=40, node_color="lightgrey", edge_color="#dde5ec")

# Draw the robot's roads on top, then its stops and the base.
    nx.draw_networkx_edges(ROADS, pos=Positions, edgelist=route_edges, ax=ax,
                           edge_color="steelblue", width=2.5)
    stops = [building for building in labels if building != carerobot_house]
    nx.draw_networkx_nodes(ROADS, pos=Positions, nodelist=stops, ax=ax,
                           node_color="lightblue", node_size=900)
    nx.draw_networkx_nodes(ROADS, pos=Positions, nodelist=[carerobot_house], ax=ax,
                           node_color="lightgreen", node_size=900, node_shape="s")
    nx.draw_networkx_labels(ROADS, pos=Positions, labels=labels, font_size=7, ax=ax)

    if stop_number == 0:
        ax.set_title(f"Robot {robot_number} stayed at the base")
    else:
        ax.set_title(f"Robot {robot_number} route | {stop_number} stops")

    ax.set_aspect("equal")
    ax.margins(0.15)
    ax.axis("off")
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    print("Route 0 -> 42:", road_path(0, 42), travel_time(0, 42), "seconds")
    print("Route 0 -> 22:", road_path(0, 22), travel_time(0, 22), "seconds")
