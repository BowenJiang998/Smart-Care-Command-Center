# Author: Bowen Jiang and Emmanuel Nwachukwu
# Date: 12/5/2026
# Description: Display the buildings visited by one care robot during a run.

import matplotlib.pyplot as plt
import networkx as nx

from distance import Positions, carerobot_house


def show_robot_route(report, robot_number):
    if not 1 <= robot_number <= report["robot_count"]:
        raise ValueError(f"Choose a robot from 1 to {report['robot_count']}.")

    route = nx.DiGraph()
    route.add_node(carerobot_house)

    labels = {carerobot_house: "Base"}
    stop_number = 0

# visit_order contains visits from all robots in dispatch order.
    for building in report["visit_order"]:
        visit = report["buildings"][building]

        if visit["robot_number"] != robot_number:
            continue

        stop_number += 1

# Use the actual starting building recorded for this trip.
        start = visit["from_building"]
        route.add_edge(start, building)
        labels[building] = f"Stop {stop_number}\nBldg {building}"

# Place each building at its existing neighborhood coordinates.
    positions = {building: Positions[building] for building in route.nodes}

    colors = [
        "lightgreen" if building == carerobot_house else "lightblue"
        for building in route.nodes
    ]

    fig, ax = plt.subplots(figsize=(9, 7))

    nx.draw_networkx(
        route,
        pos=positions,
        labels=labels,
        node_color=colors,
        node_size=1500,
        font_size=8,
        edge_color="steelblue",
        arrows=True,
        arrowsize=20,
        ax=ax
    )

    if stop_number == 0:
        ax.set_title(f"Robot {robot_number} stayed at the base")
    else:
        ax.set_title(f"Robot {robot_number} route | {stop_number} stops")

    ax.set_aspect("equal")
    ax.margins(0.15)
    ax.axis("off")
    plt.tight_layout()
    plt.show()