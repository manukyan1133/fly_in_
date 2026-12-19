import sys

from engine import Engine
from graph import SimulationGraph
from parse import MapParser


def main() -> int:
    """Run the simulation on the map file given as argument."""
    if len(sys.argv) != 2:
        print("Usage: python3 main.py <map_file>")
        return 1

    parser = MapParser()
    try:
        parser.parse(sys.argv[1])
    except FileNotFoundError:
        print(f"Error: map file '{sys.argv[1]}' not found")
        return 1
    except (OSError, ValueError) as error:
        print(f"Error: {error}")
        return 1

    graph = SimulationGraph(parser)
    if not graph.is_connected():
        print("Error: no path connects the start hub to the end hub")
        return 1

    engine = Engine(graph, use_color=sys.stdout.isatty())
    try:
        engine.run()
    except ValueError as error:
        print(f"Error: {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
