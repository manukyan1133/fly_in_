from typing import Optional, Dict
from models import Zone, Connection, ZoneType


class MapParser:
    """Parses a map file and creates Zone and Connection objects."""

    def __init__(self) -> None:
        """Initialize parser with empty data structures."""
        self.nb_drones: int = 0
        self.zones: dict[str, Zone] = {}
        self.connections: list[Connection] = []
        self.start: Optional[str] = None
        self.end: Optional[str] = None
        self._pending_connections: list[tuple[str, int]] = []

    def parse(self, filepath: str) -> None:
        """Read and parse the map file."""
        with open(filepath, "r") as file:
            for line_num, line in enumerate(file, start=1):
                line = line.strip()

                if '#' in line:
                    line = line[:line.index('#')].strip()
                if not line:
                    continue

                if line.startswith('nb_drones'):
                    self._parse_nb_drones(line, line_num)
                elif line.startswith(('hub:', 'start_hub:', 'end_hub:')):
                    self._parse_zone(line, line_num)
                elif line.startswith('connection:'):
                    # Connections are parsed after all zones are known, so
                    # a missing start/end hub is reported first.
                    self._pending_connections.append((line, line_num))
                else:
                    raise ValueError(
                        f"Line {line_num}: Invalid syntax: {line}")
        if self.nb_drones < 1:
            raise ValueError(
                "Map must define 'nb_drones' as a positive integer")
        if self.start is None:
            raise ValueError("Map has no start_hub")
        if self.end is None:
            raise ValueError("Map has no end_hub")
        for line, line_num in self._pending_connections:
            self._parse_connection(line, line_num)

    def _parse_nb_drones(self, line: str, line_num: int) -> None:
        """Parse the nb_drones line."""
        parts = line.split(":")
        value = parts[1].strip()
        count = int(value)
        if count < 1:
            raise ValueError(f"Line {line_num}: nb_drones must be at least 1")
        self.nb_drones = count

    def _parse_zone(self, line: str, line_num: int) -> None:
        """Parse a hub/start_hub/end_hub line and create a Zone."""
        prefix, rest = line.split(":", 1)
        prefix = prefix.strip()
        rest = rest.strip()
        meta: Dict[str, str] = {}
        if '[' in rest and ']' in rest:
            meta_str = rest[rest.index('[') + 1:rest.index(']')]
            rest = rest[:rest.index('[')].strip()
            meta = self._parse_metadata(meta_str, line_num)
        parts = rest.split()
        if len(parts) != 3:
            raise ValueError(f"Line {line_num}: Invalid zone format")
        name, x_str, y_str = parts
        if '-' in name or ' ' in name:
            raise ValueError(
                f"Line {line_num}: Zone name cannot contain '-' or ' '")
        if name in self.zones:
            raise ValueError(
                f"Line {line_num}: Duplicate zone name '{name}'")
        zone_type = ZoneType(meta.get('zone', 'normal'))
        if zone_type == ZoneType.blocked:
            pass
        color = meta.get('color', None)
        max_drones = int(meta.get('max_drones', 1))
        if max_drones < 1:
            raise ValueError("max_drones must be positive")

        zone = Zone(
            name=name,
            zone_type=zone_type,
            x=int(x_str),
            y=int(y_str),
            color=color,
            max_drones=max_drones
        )
        self.zones[name] = zone

        if prefix == 'start_hub':
            if self.start is not None:
                raise ValueError(
                    f"Line {line_num}: Multiple start_hub defined")
            self.start = name
        elif prefix == 'end_hub':
            if self.end is not None:
                raise ValueError(
                    f"Line {line_num}: Multiple end_hub defined")
            self.end = name

    def _parse_connection(self, line: str, line_num: int) -> None:
        """Parse a connection line and create a Connection."""
        _, rest = line.split(":", 1)
        rest = rest.strip()

        # extract metadata
        meta: Dict[str, str] = {}
        if '[' in rest and ']' in rest:
            meta_str = rest[rest.index('[') + 1:rest.index(']')]
            rest = rest[:rest.index('[')].strip()
            meta = self._parse_metadata(meta_str, line_num)

        # split zone names
        if '-' not in rest:
            raise ValueError(
                f"Line {line_num}: Invalid connection format")
        zone_a, zone_b = rest.split('-')
        zone_a = zone_a.strip()
        zone_b = zone_b.strip()

        # validate zones exist
        if zone_a not in self.zones:
            raise ValueError(
                f"Line {line_num}: Unknown zone '{zone_a}'")
        if zone_b not in self.zones:
            raise ValueError(
                f"Line {line_num}: Unknown zone '{zone_b}'")

        # check duplicate connection
        for conn in self.connections:
            if (conn.zone_a == zone_a and conn.zone_b == zone_b) or \
               (conn.zone_a == zone_b and conn.zone_b == zone_a):
                raise ValueError(
                    f"Line {line_num}: Duplicate connection "
                    f"'{zone_a}-{zone_b}'")

        # get capacity
        max_link_capacity = int(meta.get('max_link_capacity', 1))
        if max_link_capacity < 1:
            raise ValueError("max_link_capacity must be positive")

        # create connection
        conn = Connection(zone_a, zone_b, max_link_capacity)
        self.connections.append(conn)

    def _parse_metadata(self, meta: str, line_num: int) -> Dict[str, str]:
        """Parse metadata string like 'zone=normal color=green'."""
        result: Dict[str, str] = {}
        if not meta:
            return result
        parts = meta.strip().split()
        for part in parts:
            if '=' not in part:
                raise ValueError(f"Line {line_num}: Invalid metadata '{part}'")
            key, value = part.split("=")
            result[key] = value
        return result
