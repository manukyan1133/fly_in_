import heapq
from typing import Dict, List, Optional, Set, Tuple

from graph import SimulationGraph
from models import Zone, ZoneType

State = Tuple[str, int]


class Reservations:
    """Tracks how many drones use each zone and link at each turn."""

    def __init__(self) -> None:
        """Start with nothing reserved."""
        self.zone_use: Dict[State, int] = {}
        self.link_use: Dict[Tuple[str, str, int], int] = {}

    def zone_count(self, name: str, turn: int) -> int:
        """Return drones present in a zone after the given turn."""
        return self.zone_use.get((name, turn), 0)

    def link_count(self, a: str, b: str, turn: int) -> int:
        """Return drones starting to cross a link during the turn."""
        first, second = sorted((a, b))
        return self.link_use.get((first, second, turn), 0)

    def reserve_zone(self, name: str, turn: int) -> None:
        """Add one drone to a zone at a given turn."""
        key = (name, turn)
        self.zone_use[key] = self.zone_use.get(key, 0) + 1

    def reserve_link(self, a: str, b: str, turn: int) -> None:
        """Add one drone to a link at a given turn."""
        first, second = sorted((a, b))
        key = (first, second, turn)
        self.link_use[key] = self.link_use.get(key, 0) + 1


class Pathfinder:
    """Plans a collision-free timeline for every drone."""

    def __init__(self, graph: SimulationGraph) -> None:
        """Prepare link capacities, reservations and a search horizon."""
        self.graph = graph
        self.reservations = Reservations()
        self.link_capacity: Dict[Tuple[str, str], int] = {}
        for conn in graph.connections:
            first, second = sorted((conn.zone_a, conn.zone_b))
            self.link_capacity[(first, second)] = conn.max_link_capacity
        # upper bound on turns so an unsolvable search always stops
        self.horizon = (len(graph.zones) + graph.nb_drones) * 4

    def _zone_free(self, zone: Zone, turn: int) -> bool:
        """Check if a zone can hold one more drone at this turn."""
        if zone.name in (self.graph.start, self.graph.end):
            return True  # start and end have no capacity limit
        used = self.reservations.zone_count(zone.name, turn)
        return used < zone.max_drones

    def _link_free(self, a: str, b: str, turn: int) -> bool:
        """Check if a link can take one more drone at this turn."""
        first, second = sorted((a, b))
        capacity = self.link_capacity.get((first, second), 1)
        return self.reservations.link_count(a, b, turn) < capacity

    def plan_drone(self) -> Optional[List[str]]:
        """Find the earliest-arrival timeline for one drone."""
        start = self.graph.start
        end = self.graph.end
        if start is None or end is None:
            return None

        # heap entry: (turn, non_priority_steps, zone, prev_zone, prev_turn)
        heap: List[Tuple[int, int, str, str, int]] = [(0, 0, start, "", -1)]
        parent: Dict[State, State] = {}
        visited: Set[State] = set()

        while heap:
            turn, penalty, name, prev_name, prev_turn = heapq.heappop(heap)
            state = (name, turn)
            if state in visited:
                continue
            visited.add(state)
            parent[state] = (prev_name, prev_turn)

            if name == end:
                chain = self._chain(parent, state)
                self._reserve(chain)
                return self._timeline(chain)
            if turn >= self.horizon:
                continue

            zone = self.graph.zones[name]

            # option 1: wait in the current zone for one turn
            if self._zone_free(zone, turn + 1):
                heapq.heappush(heap, (turn + 1, penalty, name, name, turn))

            # option 2: move to a neighbour
            for neighbour in zone.neighbours:
                depart = turn + 1
                arrive = turn + neighbour.get_cost()  # 1 or 2 turns
                if not self._link_free(name, neighbour.name, depart):
                    continue
                if not self._zone_free(neighbour, arrive):
                    continue
                # priority zones win ties because they add no penalty
                extra = 0 if neighbour.zone_type == ZoneType.priority else 1
                heapq.heappush(
                    heap,
                    (arrive, penalty + extra, neighbour.name, name, turn))
        return None

    def _chain(self, parent: Dict[State, State], goal: State) -> List[State]:
        """Walk parents back from the goal to build the state chain."""
        chain = [goal]
        while parent[chain[-1]][1] != -1:
            chain.append(parent[chain[-1]])
        chain.reverse()
        return chain

    def _reserve(self, chain: List[State]) -> None:
        """Write the chosen route into the reservation table."""
        for prev, cur in zip(chain, chain[1:]):
            prev_name, prev_turn = prev
            name, turn = cur
            if prev_name != name:  # a move, not a wait
                self.reservations.reserve_link(prev_name, name, prev_turn + 1)
            self.reservations.reserve_zone(name, turn)

    def _timeline(self, chain: List[State]) -> List[str]:
        """Turn the chain into one location label per turn."""
        labels: List[str] = []
        for prev, cur in zip(chain, chain[1:]):
            prev_name, prev_turn = prev
            name, turn = cur
            if turn - prev_turn == 2:  # restricted: one turn in flight
                labels.append(f"{prev_name}-{name}")
            labels.append(name)
        return labels

    def plan_all(self) -> List[List[str]]:
        """Plan every drone in order and return all timelines."""
        plans: List[List[str]] = []
        for number in range(1, self.graph.nb_drones + 1):
            plan = self.plan_drone()
            if plan is None:
                raise ValueError(f"No path found for drone D{number}")
            plans.append(plan)
        return plans
