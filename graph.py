from parse import MapParser


class SimulationGraph:
    """Holds all zones and connections for the simulation."""

    def __init__(self, parser: MapParser) -> None:
        """Build graph from parsed map data."""
        self.zones = parser.zones
        self.connections = parser.connections
        self.start = parser.start
        self.end = parser.end
        self.nb_drones = parser.nb_drones
        self._build_adjacency()  # connect neighbours

    def _build_adjacency(self) -> None:
        """Connect zones to their neighbours based on connections."""

        for conn in self.connections:
            zone_a = self.zones[conn.zone_a]
            zone_b = self.zones[conn.zone_b]

            if zone_a.zone_type.value != 'blocked' and \
               zone_b.zone_type.value != 'blocked':
                zone_a.neighbours.append(zone_b)
                zone_b.neighbours.append(zone_a)

    def is_connected(self) -> bool:
        """Check if a path exists from start to end using BFS."""
        if not self.start or not self.end:
            return False
        visited = set()
        queue = [self.start]
        while queue:
            current = queue.pop(0)
            if current == self.end:
                return True
            if current in visited:
                continue
            visited.add(current)
            for neighbour in self.zones[current].neighbours:
                if neighbour.name not in visited:
                    queue.append(neighbour.name)
        return False
