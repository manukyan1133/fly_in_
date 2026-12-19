from models import Zone
from typing import List, Optional


class Drone:
    """Represents a drone in the simulation."""

    def __init__(self, drone_id: int, start_zone: Zone) -> None:
        """Initialize drone with id and starting zone."""
        self.id = drone_id
        self.current_zone = start_zone
        self.path: List[Zone] = []
        self.delivered: bool = False
        self.step_index: int = 0

    def next_zone(self) -> Optional[Zone]:
        """Return the next zone in the path or None if done."""
        if self.step_index < len(self.path):
            return self.path[self.step_index]
        return None

    def move(self) -> None:
        """Move drone to next zone in path."""
        next_z = self.next_zone()
        if next_z:
            self.current_zone.remove_drone()
            self.current_zone = next_z
            self.current_zone.add_drone()
            self.step_index += 1

    def __repr__(self) -> str:
        """Return string representation of drone."""
        return f"D{self.id}@{self.current_zone.name}"
