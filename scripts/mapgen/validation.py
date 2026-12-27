"""Post-compilation validation: reachability, palette, passthrough."""

from __future__ import annotations

from mapgen import EntryContext, Warning
from mapgen.builder import collect_passable_chars
from mapgen.constants import COMPILER_KEYS
from mapgen.grid import EMPTY_CELL_CHAR, MAPGEN_SIZE, Grid
from mapgen.known_palettes import PaletteRegistry
from mapgen.room import Room
from mapgen.schema import EntrySpec, RoomSpec
from mapgen.stairs import collect_stair_positions


class PostValidator:
    """Runs post-build checks against a compiled entry and produces warnings."""

    def __init__(self, palette_registry: PaletteRegistry) -> None:
        self._palette_registry = palette_registry

    def validate(
        self,
        ctx: EntryContext,
        grid: Grid,
        rooms: dict[str, Room],
        room_specs: dict[str, RoomSpec],
        spec: EntrySpec,
    ) -> list[Warning]:
        warnings: list[Warning] = []

        stair_positions = collect_stair_positions(spec.features, spec.global_tiles, room_specs)
        ctx.stair_positions = stair_positions

        passable_chars = collect_passable_chars(rooms, spec)

        entry_points = self._find_entry_points(
            grid,
            passable_chars,
            stair_positions,
        )

        if entry_points:
            unreachable = grid.find_unreachable_cells(entry_points, passable_chars)
            if unreachable:
                warnings.append(
                    Warning(
                        code="unreachable_cells",
                        message=f"{len(unreachable)} passable cells are unreachable",
                        detail=str(unreachable[:5]) + ("..." if len(unreachable) > 5 else ""),
                    )
                )
        else:
            warnings.append(
                Warning(
                    code="no_entry_point",
                    message="No entry point found — skipping reachability check",
                )
            )

        warnings.extend(self._check_palette_chars(grid, EMPTY_CELL_CHAR, spec.palette))
        warnings.extend(self._check_passthrough_collision(ctx))
        return warnings

    @staticmethod
    def _find_entry_points(
        grid: Grid,
        passable_chars: set[str],
        stair_positions: set[tuple[int, int]],
    ) -> list[tuple[int, int]]:
        if stair_positions:
            return [
                (x, y)
                for x, y in stair_positions
                if grid.is_in_bounds(x, y) and grid.get(x, y) in passable_chars
            ]

        perimeter_passable: list[tuple[int, int]] = []
        for x in range(MAPGEN_SIZE):
            if grid.get(x, 0) in passable_chars:
                perimeter_passable.append((x, 0))
            if grid.get(x, MAPGEN_SIZE - 1) in passable_chars:
                perimeter_passable.append((x, MAPGEN_SIZE - 1))
        for y in range(1, MAPGEN_SIZE - 1):
            if grid.get(0, y) in passable_chars:
                perimeter_passable.append((0, y))
            if grid.get(MAPGEN_SIZE - 1, y) in passable_chars:
                perimeter_passable.append((MAPGEN_SIZE - 1, y))

        return perimeter_passable

    def _check_palette_chars(
        self, grid: Grid, fill_char: str, palette_names: list[str]
    ) -> list[Warning]:
        warnings: list[Warning] = []
        used_chars = grid.collect_used_chars(fill_char=fill_char)
        known_palettes = [
            name for name in palette_names if self._palette_registry.get_palette(name) is not None
        ]
        for ch in used_chars:
            if any(self._palette_registry.is_char_known(name, ch) for name in known_palettes):
                continue
            if not known_palettes:
                continue
            warnings.append(
                Warning(
                    code="undefined_palette_char",
                    message=(
                        f"Character '{ch}' not defined in any of {known_palettes}"
                        if len(known_palettes) > 1
                        else f"Character '{ch}' not defined in palette '{known_palettes[0]}'"
                    ),
                )
            )
        return warnings

    @staticmethod
    def _check_passthrough_collision(ctx: EntryContext) -> list[Warning]:
        collisions = set(ctx.pass_through.keys()) & COMPILER_KEYS
        if not collisions:
            return []
        return [
            Warning(
                code="passthrough_collision",
                message=f"Pass-through keys {collisions} will override compiler-generated fields",
            )
        ]
