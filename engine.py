from typing import Dict, List

from drone import Drone
from graph import SimulationGraph
from pathfinder import Pathfinder

RESET = "\033[0m"
ANSI_COLORS: Dict[str, str] = {
    "black": "\033[30m",
    "red": "\033[31m",
    "green": "\033[32m",
    "yellow": "\033[33m",
    "blue": "\033[34m",
    "magenta": "\033[35m",
    "cyan": "\033[36m",
    "white": "\033[37m",
    "gray": "\033[90m",
    "orange": "\033[38;5;208m",
    "brown": "\033[38;5;94m",
    "purple": "\033[38;5;93m",
    "pink": "\033[38;5;213m",
}


class Engine:
    """Replays the planned drone timelines turn by turn."""

    def __init__(self, graph: SimulationGraph,
                 use_color: bool = False) -> None:
        """Create the drones and prepare the simulation."""
        self.graph = graph
        self.use_color = use_color
        self.turns: int = 0
        self.drones: List[Drone] = []
        self.plans: List[List[str]] = []

    def _colorize(self, text: str, zone_name: str) -> str:
        """Wrap text in the ANSI colour of the destination zone."""
        if not self.use_color:
            return text
        color = self.graph.zones[zone_name].color
        if color is None or color not in ANSI_COLORS:
            return text  # any single-word colour is valid, unknown = plain
        return f"{ANSI_COLORS[color]}{text}{RESET}"

    def _prepare(self) -> None:
        """Plan all drones and create the Drone objects."""
        start_name = self.graph.start
        if start_name is None:
            raise ValueError("No start zone defined")
        start_zone = self.graph.zones[start_name]
        self.plans = Pathfinder(self.graph).plan_all()
        self.drones = [
            Drone(number, start_zone)
            for number in range(1, self.graph.nb_drones + 1)
        ]

    def run(self) -> int:
        """Print every turn and return the total number of turns."""
        self._prepare()
        start_name = str(self.graph.start)
        end_name = str(self.graph.end)
        longest = max(len(plan) for plan in self.plans)

        for turn in range(longest):
            moves: List[str] = []
            for drone, plan in zip(self.drones, self.plans):
                if turn >= len(plan):
                    continue  # already delivered
                label = plan[turn]
                previous = plan[turn - 1] if turn > 0 else start_name
                if label == previous:
                    continue  # drone waits, so it is omitted
                destination = label.split("-")[-1]
                moves.append(
                    self._colorize(f"D{drone.id}-{label}", destination))
                if "-" not in label:  # arrived in a zone, not in flight
                    drone.current_zone = self.graph.zones[label]
                    if label == end_name:
                        drone.delivered = True
            if moves:
                print(" ".join(moves))
                self.turns += 1
        return self.turns
