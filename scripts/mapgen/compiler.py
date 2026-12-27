"""Thin compiler orchestrator coordinating builder, validation, and emission."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from mapgen import CompileError, CompileErrorGroup, EntryContext
from mapgen.builder import build_grid
from mapgen.grid import EMPTY_CELL_CHAR
from mapgen.json_emitter import emit_json_array
from mapgen.known_palettes import PaletteRegistry
from mapgen.schema import DSLDocument, EntrySpec
from mapgen.stairs import validate_stairs
from mapgen.validation import PostValidator


class Compiler:
    """Compiles parsed DSL documents into CDDA mapgen JSON."""

    def __init__(self, palette_paths: list[Path] | None = None) -> None:
        self.palette_registry = PaletteRegistry(palette_paths)
        self._validator = PostValidator(self.palette_registry)

    def compile_entry(self, spec: EntrySpec) -> EntryContext:
        grid, rooms, build_warnings = build_grid(spec)
        ctx = EntryContext(
            om_terrain=spec.om_terrain,
            fill_ter=spec.fill_ter,
            palette=spec.palette,
            grid=grid,
            pass_through=spec.pass_through,
            warnings=build_warnings,
        )
        post_warnings = self._validator.validate(
            ctx,
            grid,
            rooms,
            spec.rooms,
            spec,
        )
        ctx.warnings = build_warnings + post_warnings
        return ctx

    def compile(self, doc: DSLDocument) -> list[EntryContext]:
        entries: list[EntryContext] = []
        errors: list[CompileError] = []
        for entry_spec in doc.entries:
            try:
                ctx = self.compile_entry(entry_spec)
                entries.append(ctx)
            except CompileError as e:
                errors.append(e)
        if errors:
            raise CompileErrorGroup(errors)
        stair_errors = validate_stairs(entries)
        if stair_errors:
            raise CompileErrorGroup(stair_errors)
        return entries

    def emit(self, entries: list[EntryContext]) -> list[dict[str, Any]]:
        return emit_json_array(entries)

    def explain_chars(self, ctx: EntryContext) -> list[str]:
        used_chars = ctx.grid.collect_used_chars(fill_char=EMPTY_CELL_CHAR)
        if not used_chars:
            return []

        lines = ["Characters used:"]
        for ch in sorted(used_chars):
            definitions = []
            for key in ("terrain", "furniture"):
                mapping = ctx.pass_through.get(key)
                if isinstance(mapping, dict) and ch in mapping:
                    definitions.append(f"{key}: {mapping[ch]}")
            if definitions:
                lines.append(f"  {ch} → {', '.join(definitions)}")
                continue
            for palette_name in ctx.palette:
                palette_meaning = self.palette_registry.explain_char(palette_name, ch)
                if palette_meaning is not None:
                    lines.append(f"  {ch} → {palette_meaning:<18} (palette: {palette_name})")
                    break
            else:
                lines.append(f"  {ch} → {'(unknown)':<18}")
        return lines
