"""Explicit door placement."""

from __future__ import annotations

from mapgen import (
    DoorNotOnWallError,
    RoomNotAdjacentError,
    Warning,
)
from mapgen.grid import Grid
from mapgen.room import (
    DEFAULT_DOOR_SIDE,
    Room,
    compute_contained_door_position,
    compute_door_position,
)
from mapgen.schema import EntrySpec


def place_doors(
    spec: EntrySpec,
    rooms: dict[str, Room],
    grid: Grid,
    warnings: list[Warning],
) -> None:
    for door in spec.doors:
        room_a = rooms[door.from_room]
        room_b = rooms[door.to_room]
        if room_a.contains(room_b) or room_b.contains(room_a):
            container = room_a if room_a.contains(room_b) else room_b
            inner = room_b if room_a.contains(room_b) else room_a
            side = door.side if door.side else DEFAULT_DOOR_SIDE
            door_x, door_y = compute_contained_door_position(
                container,
                inner,
                offset=door.offset,
                side=side,
            )
        elif room_a.is_adjacent_to(room_b):
            try:
                door_x, door_y = compute_door_position(
                    room_a,
                    room_b,
                    offset=door.offset,
                )
            except RoomNotAdjacentError:
                door_x, door_y = compute_door_position(
                    room_b,
                    room_a,
                    offset=door.offset,
                )
        else:
            raise RoomNotAdjacentError(
                f"Rooms '{door.from_room}' and '{door.to_room}' are neither adjacent nor contained"
            )
        cell_char = grid.get(door_x, door_y)
        wall_chars = {room_a.wall_char, room_b.wall_char}
        if cell_char not in wall_chars:
            raise DoorNotOnWallError(
                f"Door at ({door_x},{door_y}) between '{door.from_room}' and "
                f"'{door.to_room}' is not on a wall (found '{cell_char}')"
            )
        if door.char in wall_chars:
            warnings.append(
                Warning(
                    code="invisible_door",
                    message=f"Door char '{door.char}' matches wall char "
                    f"of room '{door.from_room}' or '{door.to_room}'",
                )
            )
        grid.place(door_x, door_y, door.char)
