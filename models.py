from enum import Enum
from typing import Optional


class ZoneType(str, Enum):
    """Enum representing valid zone types."""
    normal = "normal"
    restricted = "restricted"
    priority = "priority"
    blocked = "blocked"


class Zone:
    """Represents a zone in the drone simulation map."""

    def __init__(self, name: str, zone_type: ZoneType,
                 x: int, y: int,
                 color: Optional[str] = None,
                 max_drones: int = 1) -> None:
        """Initialize zone with name and type."""
        self.name = name
        self.zone_type = zone_type
        self.x = x
        self.y = y
        self.color = color
        self.max_drones = max_drones
        self.current_drones: int = 0
        self.neighbours: list['Zone'] = []

    def is_full(self) -> bool:
        """Check if zone has reached maximum drone capacity."""
        return self.current_drones >= self.max_drones

    def add_drone(self) -> None:
        """Add a drone to this zone."""
        self.current_drones += 1

    def remove_drone(self) -> None:
        """Remove a drone from this zone."""
        self.current_drones -= 1

    def get_cost(self) -> int:
        """Return movement cost based on zone type."""
        if self.zone_type == ZoneType.restricted:
            return 2
        return 1

    def __repr__(self) -> str:
        """Return string representation of zone."""
        return f"Zone({self.name})"


class Connection:
    """Represents a connection between two zones."""

    def __init__(self, zone_a: str, zone_b: str,
                 max_link_capacity: int = 1) -> None:
        """Initialize connection between two zones."""
        self.zone_a = zone_a
        self.zone_b = zone_b
        self.max_link_capacity = max_link_capacity
        self.current_drones: int = 0

    def is_full(self) -> bool:
        """Check if connection has reached maximum capacity."""
        return self.current_drones >= self.max_link_capacity

    def add_drone(self) -> None:
        """Add a drone to this connection."""
        self.current_drones += 1

    def remove_drone(self) -> None:
        """Remove a drone from this connection."""
        self.current_drones -= 1
