"""Matplotlib visualizer for the Fly-in drone simulation.

Usage:
    python3 visualizer.py maps/map.txt
    python3 visualizer.py maps/map.txt --save out.gif
    python3 visualizer.py maps/map.txt --steps 30 --interval 25

Controls (interactive window):
    space : pause / resume
    r     : restart
"""

import argparse
import math
import sys
from typing import Dict, List, Optional, Tuple

import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.axes import Axes
from matplotlib.colors import is_color_like
from matplotlib.backend_bases import Event, KeyEvent
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Circle
from matplotlib.text import Text

from graph import SimulationGraph
from models import Zone, ZoneType
from parse import MapParser
from pathfinder import Pathfinder

Point = Tuple[float, float]

DEFAULT_ZONE_COLOR = "lightgray"
DRONE_PALETTE: List[str] = [
    "#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4",
    "#46f0f0", "#f032e6", "#9a6324", "#800000", "#008080",
]


class Timeline:
    """Convert the planned drone timelines into positions per turn.

    The pathfinder returns, for each drone, one label per turn: either a
    zone name, or ``origin-destination`` while the drone is in flight
    towards a restricted zone.
    """

    def __init__(self, graph: SimulationGraph,
                 plans: List[List[str]]) -> None:
        """Store the graph and build the list of turn states."""
        self.graph = graph
        self.plans = plans
        start = graph.start
        if start is None:
            raise ValueError("No start zone defined")
        self.start: str = start
        self.states: List[List[str]] = self._build_states()

    def _build_states(self) -> List[List[str]]:
        """Return states[turn][drone] = label (zone or 'a-b' in flight)."""
        longest = max(len(plan) for plan in self.plans)
        states: List[List[str]] = [[self.start] * len(self.plans)]
        for turn in range(longest):
            row: List[str] = []
            for plan in self.plans:
                if turn < len(plan):
                    row.append(plan[turn])
                else:
                    row.append(plan[-1])  # delivered: stays at the end
            # Skip turns where nobody moves (same as the text output).
            if row != states[-1]:
                states.append(row)
        return states

    def _coord(self, name: str) -> Point:
        """Return the (x, y) coordinates of a zone."""
        zone = self.graph.zones[name]
        return (float(zone.x), float(zone.y))

    def _anchor(self, label: str) -> Point:
        """Return the visual point of a label.

        For an in-flight label ``a-b`` the drone sits on the middle of the
        connection. For a zone label it sits on the zone itself.
        """
        if label in self.graph.zones:
            return self._coord(label)
        origin, destination = label.split("-", 1)
        ax, ay = self._coord(origin)
        bx, by = self._coord(destination)
        return ((ax + bx) / 2.0, (ay + by) / 2.0)

    def position(self, drone: int, turn: int, t: float) -> Point:
        """Return the drone position between turn and turn + 1.

        Args:
            drone: zero based drone index.
            turn: index of the state the drone is leaving.
            t: interpolation factor between 0.0 and 1.0.
        """
        before = self.states[turn][drone]
        after = self.states[min(turn + 1, len(self.states) - 1)][drone]
        x0, y0 = self._anchor(before)
        x1, y1 = self._anchor(after)
        return (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)

    def delivered(self, turn: int) -> int:
        """Return how many drones are in the end zone at this turn."""
        end = self.graph.end
        return sum(1 for label in self.states[turn] if label == end)

    @property
    def total_turns(self) -> int:
        """Return the number of simulation turns."""
        return len(self.states) - 1


class GraphView:
    """Draw the static part of the map: zones, links and legend."""

    def __init__(self, graph: SimulationGraph, ax: Axes) -> None:
        """Remember the graph and the axes to draw on."""
        self.graph = graph
        self.ax = ax

    @staticmethod
    def zone_color(zone: Zone) -> str:
        """Return a valid matplotlib color for a zone."""
        if zone.color and is_color_like(zone.color):
            return zone.color
        return DEFAULT_ZONE_COLOR

    def draw(self) -> None:
        """Draw links first (under the zones), then the zones."""
        self._draw_links()
        self._draw_zones()
        self._draw_legend()
        self.ax.set_aspect("equal", adjustable="datalim")
        self.ax.margins(0.12)
        self.ax.grid(True, linestyle=":", alpha=0.3)
        self.ax.set_xlabel("x")
        self.ax.set_ylabel("y")

    def _draw_links(self) -> None:
        """Draw every connection with its capacity label."""
        for conn in self.graph.connections:
            a = self.graph.zones[conn.zone_a]
            b = self.graph.zones[conn.zone_b]
            blocked = (a.zone_type == ZoneType.blocked
                       or b.zone_type == ZoneType.blocked)
            self.ax.plot(
                [a.x, b.x], [a.y, b.y],
                color="#cccccc" if blocked else "#555555",
                linestyle=":" if blocked else "-",
                linewidth=1 + 0.6 * min(conn.max_link_capacity, 5),
                zorder=1,
            )
            self.ax.text(
                (a.x + b.x) / 2.0, (a.y + b.y) / 2.0,
                str(conn.max_link_capacity),
                fontsize=7, ha="center", va="center", zorder=2,
                bbox={"boxstyle": "round,pad=0.15", "fc": "white",
                      "ec": "#999999", "lw": 0.5},
            )

    def _draw_zones(self) -> None:
        """Draw every zone as a circle styled by its type."""
        for zone in self.graph.zones.values():
            self._draw_zone(zone)

    def _draw_zone(self, zone: Zone) -> None:
        """Draw one zone with its name and capacity."""
        face = self.zone_color(zone)
        edge, style, width = "black", "-", 1.2
        if zone.zone_type == ZoneType.restricted:
            edge, style, width = "red", "--", 2.2
        elif zone.zone_type == ZoneType.priority:
            edge, width = "goldenrod", 3.0
        elif zone.zone_type == ZoneType.blocked:
            face, edge = "#dddddd", "gray"
        if zone.name in (self.graph.start, self.graph.end):
            width = 3.2
        self.ax.scatter(
            [zone.x], [zone.y], s=900, c=face, edgecolors=edge,
            linewidths=width, linestyles=style, zorder=3,
        )
        if zone.zone_type == ZoneType.blocked:
            self.ax.scatter([zone.x], [zone.y], s=300, c="gray",
                            marker="x", zorder=4)
        cap = ""
        if zone.name not in (self.graph.start, self.graph.end):
            cap = f" ({zone.max_drones})"
        tag = ""
        if zone.name == self.graph.start:
            tag = "START\n"
        elif zone.name == self.graph.end:
            tag = "END\n"
        self.ax.annotate(
            f"{tag}{zone.name}{cap}", (zone.x, zone.y),
            textcoords="offset points", xytext=(0, 20),
            ha="center", fontsize=8, zorder=6,
        )

    def _draw_legend(self) -> None:
        """Add a small legend explaining the zone styles."""
        handles: List[Line2D] = [
            Line2D([], [], marker="o", color="w", markerfacecolor="white",
                   markeredgecolor="black", markersize=10, label="normal"),
            Line2D([], [], marker="o", color="w", markerfacecolor="white",
                   markeredgecolor="goldenrod", markeredgewidth=2.5,
                   markersize=10, label="priority"),
            Line2D([], [], marker="o", color="w", markerfacecolor="white",
                   markeredgecolor="red", markeredgewidth=2,
                   markersize=10, label="restricted (2 turns)"),
            Line2D([], [], marker="x", color="gray", linestyle="None",
                   markersize=8, label="blocked"),
        ]
        self.ax.legend(handles=handles, loc="upper left", fontsize=8,
                       framealpha=0.9)


class DroneAnimator:
    """Animate drones moving point by point along the planned paths."""

    def __init__(self, graph: SimulationGraph, timeline: Timeline,
                 steps: int = 20, interval: int = 30) -> None:
        """Create the figure and the animated artists."""
        self.graph = graph
        self.timeline = timeline
        self.steps = max(1, steps)
        self.interval = interval
        self.nb = len(timeline.plans)
        self.paused = False
        self.fig: Figure
        self.fig, self.ax = plt.subplots(figsize=(11, 8))
        GraphView(graph, self.ax).draw()
        self.colors = [DRONE_PALETTE[i % len(DRONE_PALETTE)]
                       for i in range(self.nb)]
        self.bodies: List[Circle] = []
        self.labels: List[Text] = []
        self._create_artists()
        self.title = self.ax.set_title("")
        self.anim: Optional[FuncAnimation] = None
        self.fig.canvas.mpl_connect("key_press_event", self._on_key)

    def _create_artists(self) -> None:
        """Create one circle and one label per drone."""
        radius = 0.1
        for index in range(self.nb):
            body = Circle((0, 0), radius, fc=self.colors[index],
                          ec="black", lw=1, zorder=10)
            self.ax.add_patch(body)
            label = self.ax.text(0, 0, str(index + 1), fontsize=6,
                                 ha="center", va="center", color="white",
                                 weight="bold", zorder=11)
            self.bodies.append(body)
            self.labels.append(label)

    @property
    def nb_frames(self) -> int:
        """Return the total number of animation frames."""
        return self.timeline.total_turns * self.steps + self.steps

    def _spread(self, points: List[Point]) -> List[Point]:
        """Offset drones that share the same spot so all stay visible."""
        groups: Dict[Tuple[int, int], List[int]] = {}
        for index, (x, y) in enumerate(points):
            key = (round(x * 20), round(y * 20))
            groups.setdefault(key, []).append(index)
        result = list(points)
        for members in groups.values():
            if len(members) < 2:
                continue
            for rank, index in enumerate(members):
                angle = 2 * math.pi * rank / len(members)
                radius = 0.35 + 0.1 * (len(members) // 8)
                x, y = points[index]
                result[index] = (x + radius * math.cos(angle),
                                 y + radius * math.sin(angle))
        return result

    def _update(self, frame: int) -> List[Circle]:
        """Move every drone for the given frame."""
        turn = min(frame // self.steps, self.timeline.total_turns)
        raw = (frame % self.steps + 1) / self.steps
        t = 0.0 if turn >= self.timeline.total_turns else raw
        points = [self.timeline.position(i, turn, t)
                  for i in range(self.nb)]
        for index, (x, y) in enumerate(self._spread(points)):
            self.bodies[index].center = (x, y)
            self.labels[index].set_position((x, y))
        shown = min(turn + (1 if t >= 1.0 else 0),
                    self.timeline.total_turns)
        self.title.set_text(
            f"Fly-in | turn {shown}/{self.timeline.total_turns}"
            f" | delivered {self.timeline.delivered(shown)}/{self.nb}")
        return self.bodies

    def _on_key(self, event: Event) -> None:
        """Handle keyboard shortcuts."""
        if not isinstance(event, KeyEvent) or self.anim is None:
            return
        if event.key == " ":
            if self.paused:
                self.anim.resume()
            else:
                self.anim.pause()
            self.paused = not self.paused
        elif event.key == "r":
            self.anim.frame_seq = self.anim.new_frame_seq()

    def build(self) -> FuncAnimation:
        """Create the matplotlib animation object."""
        self.anim = FuncAnimation(
            self.fig, self._update, frames=self.nb_frames,
            interval=self.interval, blit=False, repeat=True)
        return self.anim

    def show(self) -> None:
        """Open the interactive window."""
        self.build()
        plt.show()

    def save(self, path: str) -> None:
        """Save the animation as gif/mp4 depending on the extension."""
        anim = self.build()
        anim.save(path, fps=max(1, 1000 // self.interval))


def load(map_file: str) -> Tuple[SimulationGraph, Timeline]:
    """Parse the map, plan all drones and build the timeline."""
    parser = MapParser()
    parser.parse(map_file)
    graph = SimulationGraph(parser)
    if not graph.is_connected():
        raise ValueError("no path connects the start hub to the end hub")
    plans = Pathfinder(graph).plan_all()
    return graph, Timeline(graph, plans)


def main() -> int:
    """Entry point of the visualizer."""
    cli = argparse.ArgumentParser(description="Fly-in matplotlib viewer")
    cli.add_argument("map_file", help="path to the map file")
    cli.add_argument("--steps", type=int, default=20,
                     help="frames per turn (smoothness)")
    cli.add_argument("--interval", type=int, default=30,
                     help="milliseconds between frames")
    cli.add_argument("--save", default=None,
                     help="save to a .gif / .mp4 file instead of showing")
    args = cli.parse_args()
    try:
        graph, timeline = load(args.map_file)
    except FileNotFoundError:
        print(f"Error: map file '{args.map_file}' not found")
        return 1
    except (OSError, ValueError) as error:
        print(f"Error: {error}")
        return 1
    animator = DroneAnimator(graph, timeline, args.steps, args.interval)
    if args.save:
        animator.save(args.save)
        print(f"Saved to {args.save}")
    else:
        animator.show()
    return 0


if __name__ == "__main__":
    sys.exit(main())
