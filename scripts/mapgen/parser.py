from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from mapgen import (
    CompileError,
    DuplicateRoomIdError,
    FeatureOutOfGridError,
    FeatureOutOfRoomError,
    InvalidRoomSizeError,
    RoomNotAdjacentError,
    RoomOverlapError,
)
from mapgen.constants import _RELATIVE_KEYS, KNOWN_KEYS
from mapgen.grid import MAPGEN_SIZE
from mapgen.placement import resolve_entry_layout, resolve_room_placement
from mapgen.schema import (
    DoorSpec,
    DSLDocument,
    EntrySpec,
    FeatureSpec,
    FeatureTile,
    GlobalTile,
    PlaceSpec,
    RoomSpec,
    make_room,
)
from mapgen.template import expand_template
from mapgen.utils import resolve_global_coords


def _one_char(value: Any, field: str, where: str) -> None:
    if not isinstance(value, str) or len(value) != 1:
        raise CompileError(f"{where}: '{field}' must be a single character, got {value!r}")


def _mapping(value: Any, field: str, where: str) -> None:
    if not isinstance(value, dict):
        raise CompileError(f"{where}: '{field}' must be a mapping, got {value!r}")


def _integer(value: Any, field: str, where: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise CompileError(f"{where}: '{field}' must be an integer, got {value!r}")


def _parse_placement(
    room_data: dict[str, Any],
    room_id: str,
) -> PlaceSpec | None:
    new_keys = _RELATIVE_KEYS & room_data.keys()
    if not new_keys:
        return None

    targets = [
        key for key in ("right_of", "left_of", "above", "below", "inside") if key in room_data
    ]
    if not targets:
        raise CompileError(
            f"Room '{room_id}': must specify one of 'right_of', 'left_of', "
            f"'above', 'below', or 'inside' for relative placement"
        )
    if len(targets) > 1:
        raise CompileError(
            f"Room '{room_id}': cannot specify multiple placement targets "
            f"(right_of/left_of/above/below/inside) — use exactly one"
        )

    key = targets[0]
    ref = room_data[key]
    if not isinstance(ref, str) or not ref:
        raise CompileError(f"Room '{room_id}': '{key}' must name an earlier room")
    gap = room_data.get("gap", 0)
    _integer(gap, "gap", f"Room '{room_id}'")
    if gap < 0:
        raise CompileError(f"Room '{room_id}': 'gap' must be >= 0, got {gap}")

    if key == "inside":
        return _build_inside_placement(ref, room_data.get("align", "top-left"), gap, room_id)
    side = {"right_of": "east", "left_of": "west", "above": "north", "below": "south"}[key]
    default = "top" if side in ("east", "west") else "left"
    return _build_adjacent_placement(ref, side, room_data.get("align", default), gap, room_id)


def _build_adjacent_placement(
    ref: str,
    side: str,
    align: str,
    gap: int,
    room_id: str,
) -> PlaceSpec:
    if side in ("east", "west"):
        if align not in ("top", "bottom", "center"):
            raise CompileError(
                f"Room '{room_id}': 'align' for right_of/left_of must be "
                f"top, bottom, or center, got '{align}'"
            )
    else:
        if align not in ("left", "right", "center"):
            raise CompileError(
                f"Room '{room_id}': 'align' for above/below must be "
                f"left, right, or center, got '{align}'"
            )

    return PlaceSpec(
        relative_to=ref,
        side=side,
        margin=gap,
        align=align,
    )


def _build_inside_placement(
    inside: str,
    align: str,
    gap: int,
    room_id: str,
) -> PlaceSpec:
    if align not in ("top-left", "top-right", "bottom-left", "bottom-right", "center"):
        raise CompileError(
            f"Room '{room_id}': invalid 'align' for inside placement: '{align}' — "
            "use top-left, top-right, bottom-left, bottom-right, or center"
        )
    return PlaceSpec(inside=inside, margin=gap, align=align)


def _parse_rooms(entry_data: dict[str, Any], has_layout: bool = False) -> dict[str, RoomSpec]:
    rooms_data = entry_data.get("rooms", [])

    if not isinstance(rooms_data, list):
        raise CompileError("'rooms' must be a list; give each room an explicit 'id'")

    specs: dict[str, RoomSpec] = {}
    for room_data in rooms_data:
        _mapping(room_data, "room", "Room list entry")
        room_id = room_data.get("id")
        if not isinstance(room_id, str) or not room_id:
            raise CompileError("Room missing required field: id")
        if room_id in specs:
            raise DuplicateRoomIdError(
                f"Duplicate room id: '{room_id}' — each room must have a unique id"
            )

        if "anchor" in room_data:
            raise CompileError(
                f"Room '{room_id}': replace 'anchor' with 'align' and relative placement"
            )
        if "inner_w" in room_data or "inner_h" in room_data:
            raise CompileError(
                f"Room '{room_id}': replace inner_w/inner_h with w/h including walls (add 2)"
            )
        w = room_data.get("w")
        h = room_data.get("h")
        if w is not None:
            _integer(w, "w", f"Room '{room_id}'")
        if h is not None:
            _integer(h, "h", f"Room '{room_id}'")

        wall = room_data.get("wall")
        floor = room_data.get("floor")
        if wall is None or floor is None:
            raise CompileError(f"Room '{room_id}' missing required field: wall or floor")
        _one_char(wall, "wall", f"Room '{room_id}'")
        _one_char(floor, "floor", f"Room '{room_id}'")

        if "x" in room_data or "y" in room_data:
            raise CompileError(
                f"Room '{room_id}': x/y absolute coordinates are no longer supported. "
                f"Use right_of/left_of/above/below/inside for relative placement, "
                f"or 'layout' with 'canvas.cols'/'canvas.rows' for grid-based placement."
            )

        if "place" in room_data:
            raise CompileError(
                f"Room '{room_id}': 'place' dict is no longer supported. "
                f"Use right_of/left_of/above/below/inside for relative placement instead."
            )

        if not has_layout and (w is None or h is None):
            raise CompileError(f"Room '{room_id}' missing required field: w or h")
        place = _parse_placement(room_data, room_id)
        if place:
            ref = place.inside or place.relative_to
            if ref not in specs:
                raise CompileError(
                    f"Room '{room_id}': references unknown room '{ref}'. Define '{ref}' first."
                )
        elif not has_layout and specs:
            raise CompileError(
                f"Room '{room_id}': must specify a relative placement key "
                "(right_of/left_of/above/below/inside) or use 'layout' for grid placement."
            )

        spec = RoomSpec(id=room_id, w=w or 0, h=h or 0, wall=wall, floor=floor, place=place)
        if not has_layout:
            if spec.w < 1 or spec.h < 1:
                raise InvalidRoomSizeError(
                    f"Room '{spec.id}': invalid size w={spec.w}, h={spec.h} — both must be >= 1"
                )
            if place:
                spec.x, spec.y = resolve_room_placement(place, spec.w, spec.h, specs)
            spec.validate_bounds(room_id)
        specs[room_id] = spec
    return specs


def _parse_doors(entry_data: dict[str, Any], resolved: dict[str, RoomSpec]) -> list[DoorSpec]:
    door_specs: list[DoorSpec] = []
    for door_data in entry_data.get("doors", []):
        _mapping(door_data, "door", "Door entry")
        try:
            spec = DoorSpec(
                from_room=door_data["from"],
                to_room=door_data["to"],
                char=door_data["char"],
                offset=door_data.get("offset"),
                side=door_data.get("side"),
            )
        except KeyError as e:
            raise CompileError(f"Door missing required field: {e}") from e
        where = f"Door between '{spec.from_room}' and '{spec.to_room}'"
        _one_char(spec.char, "char", where)
        if spec.offset is not None:
            _integer(spec.offset, "offset", where)
        if spec.side is not None and spec.side not in ("north", "south", "east", "west"):
            raise CompileError(
                f"{where}: invalid side '{spec.side}' — must be north, south, east, or west"
            )
        if "position" in door_data:
            raise CompileError(
                f"{where}: remove 'position'; use a zero-based 'offset' or omit it for center"
            )
        if spec.from_room not in resolved:
            known = list(resolved.keys())
            raise RoomNotAdjacentError(
                f"Door references unknown room: '{spec.from_room}'. Known rooms: {', '.join(known)}"
            )
        if spec.to_room not in resolved:
            known = list(resolved.keys())
            raise RoomNotAdjacentError(
                f"Door references unknown room: '{spec.to_room}'. Known rooms: {', '.join(known)}"
            )
        if spec.side is not None:
            room_a = make_room(resolved[spec.from_room])
            room_b = make_room(resolved[spec.to_room])
            if room_a.is_adjacent_to(room_b):
                raise CompileError(
                    f"Door between '{spec.from_room}' and '{spec.to_room}': "
                    f"'side' is only valid for contained rooms, but rooms are adjacent"
                )
        door_specs.append(spec)
    return door_specs


def _parse_features(entry_data: dict[str, Any], resolved: dict[str, RoomSpec]) -> list[FeatureSpec]:
    feature_specs: list[FeatureSpec] = []
    for feat_data in entry_data.get("features", []):
        _mapping(feat_data, "feature", "Feature entry")
        room_name = feat_data.get("room")
        if not isinstance(room_name, str) or not room_name:
            raise CompileError("Feature requires 'room'; move absolute tiles to 'global'")
        if room_name not in resolved:
            raise FeatureOutOfRoomError(f"Feature references unknown room: '{room_name}'")
        room_spec = resolved[room_name]
        tiles_data = feat_data.get("tiles", [])
        if not isinstance(tiles_data, list):
            raise CompileError(f"Feature entry: 'tiles' must be a list, got {tiles_data!r}")
        tiles: list[FeatureTile] = []
        for tile_data in tiles_data:
            where = f"Feature tile in room '{room_name}'"
            _mapping(tile_data, "tile", where)
            if "meaning" in tile_data:
                raise CompileError(
                    "Remove 'meaning'; define the character in terrain, furniture or a palette"
                )
            try:
                tile = FeatureTile(
                    char=tile_data["char"],
                    x=tile_data["x"],
                    y=tile_data["y"],
                )
            except KeyError as e:
                raise CompileError(f"{where} missing required field: {e}") from e
            _one_char(tile.char, "char", where)
            _integer(tile.x, "x", where)
            _integer(tile.y, "y", where)

            if not (0 <= tile.x < room_spec.w and 0 <= tile.y < room_spec.h):
                raise FeatureOutOfRoomError(
                    f"Feature tile at ({tile.x},{tile.y}) is outside room '{room_name}' "
                    f"(valid range: x=0-{room_spec.w - 1}, y=0-{room_spec.h - 1})"
                )
            tiles.append(tile)
        feature_specs.append(FeatureSpec(room=room_name, tiles=tiles))
    return feature_specs


def _parse_global_tiles(entry_data: dict[str, Any]) -> list[GlobalTile]:
    global_tiles: list[GlobalTile] = []
    for gt_data in entry_data.get("global", []):
        _mapping(gt_data, "global tile", "Global tile")
        if "meaning" in gt_data:
            raise CompileError(
                "Remove 'meaning'; define the character in terrain, furniture or a palette"
            )
        try:
            gt = GlobalTile(
                char=gt_data["char"],
                x=gt_data["x"],
                y=gt_data["y"],
            )
        except KeyError as e:
            raise CompileError(f"Global tile missing required field: {e}") from e
        _one_char(gt.char, "char", "Global tile")
        for coord, field in ((gt.x, "x"), (gt.y, "y")):
            if isinstance(coord, int):
                if isinstance(coord, bool):
                    raise CompileError(f"Global tile: '{field}' must be an integer, got {coord!r}")
            elif isinstance(coord, list):
                if len(coord) != 2 or any(
                    isinstance(v, bool) or not isinstance(v, int) for v in coord
                ):
                    raise CompileError(
                        f"Global tile: '{field}' must be an integer or 2-element integer list, "
                        f"got {coord!r}"
                    )
            else:
                raise CompileError(
                    f"Global tile: '{field}' must be an integer or 2-element integer list, "
                    f"got {coord!r}"
                )
        for x_val in resolve_global_coords(gt.x):
            if x_val < 0 or x_val > MAPGEN_SIZE - 1:
                raise FeatureOutOfGridError(
                    f"Global tile x={x_val} out of bounds (0-{MAPGEN_SIZE - 1})"
                )
        for y_val in resolve_global_coords(gt.y):
            if y_val < 0 or y_val > MAPGEN_SIZE - 1:
                raise FeatureOutOfGridError(
                    f"Global tile y={y_val} out of bounds (0-{MAPGEN_SIZE - 1})"
                )
        global_tiles.append(gt)
    return global_tiles


def _extract_pass_through(entry_data: dict[str, Any]) -> dict[str, Any]:
    pass_through: dict[str, Any] = {}
    for key, value in entry_data.items():
        if key not in KNOWN_KEYS:
            pass_through[key] = value
    return pass_through


def _validate_entry(entry_data: dict[str, Any]) -> EntrySpec:
    om_terrain = entry_data.get("om_terrain")
    if not isinstance(om_terrain, str) or not om_terrain:
        raise CompileError("Entry missing required field: om_terrain")

    fill_ter = entry_data.get("fill_ter", "t_floor")
    if not isinstance(fill_ter, str) or not fill_ter:
        raise CompileError(f"Entry '{om_terrain}': 'fill_ter' must be a non-empty string")
    palette = entry_data.get("palette", [])
    if not isinstance(palette, list) or any(not isinstance(p, str) for p in palette):
        raise CompileError(f"Entry '{om_terrain}': 'palette' must be a list of strings")
    layout_matrix = entry_data.get("layout")
    has_layout = layout_matrix is not None
    rooms = _parse_rooms(entry_data, has_layout=has_layout)

    layout_canvas = entry_data.get("canvas")
    if isinstance(layout_canvas, dict) and layout_canvas.keys() - {"cols", "rows"}:
        raise CompileError(
            "Entry 'canvas' only accepts cols and rows for layout; size is fixed at 24x24"
        )
    if layout_canvas is not None and layout_matrix is not None:
        resolve_entry_layout(layout_canvas, layout_matrix, rooms)
    elif layout_matrix is not None:
        raise CompileError("'layout' requires 'canvas' with 'cols' and 'rows' to define cell sizes")
    elif layout_canvas is not None:
        raise CompileError(
            "'canvas' with 'cols'/'rows' requires 'layout' matrix to define room placement"
        )

    door_specs = _parse_doors(entry_data, rooms)
    feature_specs = _parse_features(entry_data, rooms)
    global_tiles = _parse_global_tiles(entry_data)
    pass_through = _extract_pass_through(entry_data)

    return EntrySpec(
        om_terrain=om_terrain,
        fill_ter=fill_ter,
        palette=palette,
        rooms=rooms,
        doors=door_specs,
        features=feature_specs,
        global_tiles=global_tiles,
        pass_through=pass_through,
    )


def _validate_room_overlaps(entry: EntrySpec) -> None:
    room_values = list(entry.rooms.values())
    rooms = [make_room(s) for s in room_values]
    for i in range(len(rooms)):
        for j in range(i + 1, len(rooms)):
            a = rooms[i]
            b = rooms[j]
            if not a.intersects(b):
                continue
            if a.contains(b) or b.contains(a):
                continue
            if a.is_adjacent_to(b):
                continue
            raise RoomOverlapError(
                f"Rooms '{a.room_id}' (x={a.x},y={a.y},w={a.w},h={a.h}) and "
                f"'{b.room_id}' (x={b.x},y={b.y},w={b.w},h={b.h}) partially overlap — "
                f"adjust one room's position or size to eliminate overlap. "
                f"Try: move '{a.room_id}' x to {b.x + b.w} or '{b.room_id}' x to {a.x + a.w}, "
                f"or reduce width of one room."
            )


def parse_dsl(yaml_path: Path) -> DSLDocument:
    with open(yaml_path, encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    if not isinstance(raw, dict):
        raise CompileError("DSL YAML must be a mapping at top level")

    entries_data = raw.get("entries")
    if entries_data is None:
        raise CompileError("DSL YAML must contain 'entries' key")
    if not isinstance(entries_data, list):
        raise CompileError("'entries' must be a list")

    if "canvas" in raw or "center" in raw:
        raise CompileError(
            "Remove top-level 'canvas' and 'center': use fixed 24x24 placement or entry layout"
        )

    entries: list[EntrySpec] = []
    for entry_data in entries_data:
        _mapping(entry_data, "entry", "Entry")
        if "rows" in entry_data:
            raise CompileError("Direct 'rows' overrides are forbidden")
        if removed := entry_data.keys() & {"auto_doors", "no_door", "default_door_char"}:
            raise CompileError(
                f"Remove {sorted(removed)}; declare each door in 'doors' with from, to and char"
            )
        if "center" in entry_data or "meaning" in entry_data:
            raise CompileError(
                "Remove 'center' and 'meaning'; use explicit placement and tile definitions"
            )
        if "template" in entry_data or "slots" in entry_data:
            if raw.keys() - {"entries"}:
                raise CompileError("Template documents only accept 'entries' at top level")
            entry_data = expand_template(entry_data)
        entry = _validate_entry(entry_data)
        _validate_room_overlaps(entry)
        entries.append(entry)

    return DSLDocument(entries=entries)
