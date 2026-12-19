*This project has been created as part of the 42 curriculum by manmanuk.*

# Fly-in

## Description

Fly-in is an object-oriented Python simulation that routes multiple drones through a bidirectional graph of zones. It plans routes while respecting zone occupancy, connection throughput, blocked zones, and restricted-zone travel time.

The project includes a map parser, a graph representation, a pathfinding planner, a simulation engine, and terminal output with optional zone colors.

## Requirements

- Python 3.10 or newer
- `flake8` and `mypy` for code-quality checks
- No external graph library is used

## Instructions

### Installation and execution

Install the project dependencies and run the default map:

```bash
make install
make run
```

Run the program with a specific map file:

```bash
python3 main.py map.txt
python3 main.py path/to/another_map.txt
```

Useful Makefile commands:

```bash
make lint
make lint-strict
make test
make clean
```

Check the `Makefile` to confirm the exact commands and targets available in your checkout.

## Map format

The first non-comment line must be `nb_drones: <positive_integer>`. Define exactly one `start_hub`, exactly one `end_hub`, any number of `hub` entries, and then connections. Zone names cannot contain spaces or dashes. Lines may contain comments beginning with `#`.

Example map:

```text
nb_drones: 2
start_hub: start 0 0 [color=green]
hub: middle 1 0 [zone=priority max_drones=2]
end_hub: goal 2 0
connection: start-middle [max_link_capacity=1]
connection: middle-goal
```

Zone metadata supports `zone=normal|blocked|restricted|priority`, `color=<single_word>`, and `max_drones=<positive_integer>`. Connection metadata supports `max_link_capacity=<positive_integer>`. Zone and connection capacities default to 1. Start and end zone capacity metadata is ignored as required; all drones may begin at the start zone, and all delivered drones may share the end zone.

## Algorithm and implementation

The project uses an in-house time-expanded earliest-arrival search; it does not import a graph package. A search state consists of a zone and a discrete turn. The planner considers waiting, normal one-turn moves, and restricted two-turn moves. Priority zones are preferred as tie-breakers, without fractional turn costs. A graph reachability pass detects disconnected destinations before time-expanded search.

Drones are planned one at a time against a shared reservation calendar. The calendar reserves destination-zone occupancy at the end of each turn and connection departures by turn. This permits a zone vacated during a turn to become available at the end of that turn and lets a restricted connection be reused on the turn a previous drone arrives, while still limiting simultaneous departures. If no feasible schedule can be found, the program reports an error and exits unsuccessfully instead of running forever.

This is a practical reservation-based planner, not a proof of globally optimal multi-agent routing for every possible map. Correct capacity handling and termination take precedence over claiming optimality.

## Output

Each simulation turn is printed on its own line. Movements on the same turn are separated by spaces, and drones that do not move are omitted.

Normal moves use `D<ID>-<zone>`. On the departure turn of a restricted move, the connection is printed as `D<ID>-<source>-<destination>`; on its arrival turn, the destination is printed. Drones that reach the end zone are considered delivered and are no longer tracked.

Configured terminal colors are used when a color is supported; other valid color names remain accepted and are displayed without ANSI coloring.

## Visual representation

The simulation uses optional ANSI terminal colors from map metadata to highlight zone names. The turn-by-turn movement log makes drone routing and restricted-zone transit visible directly in the terminal.

## Resources

- [Python documentation](https://docs.python.org/3/)
- [Dijkstra's algorithm](https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm)
- [Multi-agent pathfinding](https://en.wikipedia.org/wiki/Multi-agent_pathfinding)

AI was used to help review edge cases, improve parser error handling, and develop regression tests. The implementation should be reviewed and understood by the project author before submission.

## Example

Input:

```text
nb_drones: 1
start_hub: start 0 0
end_hub: goal 1 0
connection: start-goal
```

Expected output:

```text
D1-goal
```
