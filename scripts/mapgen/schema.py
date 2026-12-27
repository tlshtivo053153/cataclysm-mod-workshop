from dataclasses import dataclass, field
from typing import Any

from mapgen import OutOfBoundsError
from mapgen.grid import MAPGEN_SIZE
from mapgen.room import Room


@dataclass
class PlaceSpec:
    relative_to: str | None = None
    inside: str | None = None
    side: str = "south"
    margin: int = 0
    align: str = "top-left"


@dataclass
class RoomSpec:
    """Intermediate representation of a room during DSL parsing."""

    id: str
    x: int = 0
    y: int = 0
    w: int = 0
    h: int = 0
    wall: str = ""
    floor: str = ""
    place: PlaceSpec | None = None

    def validate_bounds(self, room_id: str, context: str = "") -> None:
        if (
            self.x < 0
            or self.y < 0
            or self.x + self.w > MAPGEN_SIZE
            or self.y + self.h > MAPGEN_SIZE
        ):
            overflows: list[str] = []
            if self.x < 0:
                overflows.append(f"west by {-self.x}")
            if self.y < 0:
                overflows.append(f"north by {-self.y}")
            if self.x + self.w > MAPGEN_SIZE:
                overflows.append(f"east by {self.x + self.w - MAPGEN_SIZE}")
            if self.y + self.h > MAPGEN_SIZE:
                overflows.append(f"south by {self.y + self.h - MAPGEN_SIZE}")
            hints: list[str] = []
            overflows_text = ", ".join(overflows)
            if "east" in overflows_text:
                hints.append("try reducing w or the horizontal gap")
            if "south" in overflows_text:
                hints.append("try reducing h or the vertical gap")
            if "west" in overflows_text:
                hints.append("increase x to 0 or higher")
            if "north" in overflows_text:
                hints.append("increase y to 0 or higher")
            detail = " — " + "; ".join(hints) if hints else ""
            prefix = f"{context} " if context else ""
            raise OutOfBoundsError(
                f"Room '{room_id}': {prefix}out of bounds at ({self.x},{self.y}) w={self.w},h={self.h} "
                f"(canvas {MAPGEN_SIZE}x{MAPGEN_SIZE}) — overflows: {', '.join(overflows)}{detail}"
            )


@dataclass
class DoorSpec:
    from_room: str
    to_room: str
    char: str
    offset: int | None = None
    side: str | None = None


@dataclass
class FeatureTile:
    char: str
    x: int
    y: int


@dataclass
class FeatureSpec:
    room: str
    tiles: list[FeatureTile] = field(default_factory=list)


@dataclass
class GlobalTile:
    char: str
    x: int | list[int]
    y: int | list[int]


@dataclass
class EntrySpec:
    """Parsed representation of a single mapgen entry (one z-level)."""

    om_terrain: str
    fill_ter: str
    palette: list[str] = field(default_factory=list)
    rooms: dict[str, RoomSpec] = field(default_factory=dict)
    doors: list[DoorSpec] = field(default_factory=list)
    features: list[FeatureSpec] = field(default_factory=list)
    global_tiles: list[GlobalTile] = field(default_factory=list)
    pass_through: dict[str, Any] = field(default_factory=dict)


@dataclass
class DSLDocument:
    """Top-level container for a parsed DSL YAML document."""

    entries: list[EntrySpec] = field(default_factory=list)


def make_room(spec: RoomSpec) -> Room:
    return Room(
        room_id=spec.id,
        x=spec.x,
        y=spec.y,
        w=spec.w,
        h=spec.h,
        wall_char=spec.wall,
        floor_char=spec.floor,
    )
