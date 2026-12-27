from pathlib import Path

import pytest
from mapgen import CompileError
from mapgen.grid import MAPGEN_SIZE
from mapgen.parser import parse_dsl

FIXTURES = Path(__file__).resolve().parent / "fixtures"


class TestCanvas:
    @pytest.mark.parametrize("name", ["canvas_32", "canvas_invalid_size", "canvas_oob"])
    def test_removed_canvas(self, name):
        with pytest.raises(CompileError, match="24x24"):
            parse_dsl(FIXTURES / f"{name}.yml")

    def test_canvas_default(self):
        doc = parse_dsl(FIXTURES / "single_room.yml")
        from mapgen.compiler import Compiler

        compiler = Compiler()
        entries = compiler.compile(doc)
        assert len(entries) == 1
        grid = entries[0].grid
        assert grid.width == MAPGEN_SIZE
        assert grid.height == MAPGEN_SIZE


class TestAnchorPlacement:
    def test_anchor_adjacent_east(self):
        doc = parse_dsl(FIXTURES / "anchor_adjacent_east.yml")
        entry = doc.entries[0]
        kitchen = entry.rooms["kitchen"]
        assert kitchen.x == 8
        assert kitchen.y == 0
        assert kitchen.place is not None
        assert kitchen.place.relative_to == "living"

    def test_anchor_adjacent_with_margin(self):
        doc = parse_dsl(FIXTURES / "anchor_with_margin.yml")
        entry = doc.entries[0]
        kitchen = entry.rooms["kitchen"]
        assert kitchen.x == 10
        assert kitchen.y == 0

    def test_anchor_inside(self):
        doc = parse_dsl(FIXTURES / "anchor_inside.yml")
        entry = doc.entries[0]
        outer = entry.rooms["outer"]
        inner = entry.rooms["inner"]
        assert inner.x == outer.x + 1
        assert inner.y == outer.y + outer.h - inner.h - 1
        assert inner.place is not None
        assert inner.place.inside == "outer"

    def test_anchor_place_xy_conflict(self):
        with pytest.raises(CompileError, match="x/y"):
            parse_dsl(FIXTURES / "anchor_place_xy_conflict.yml")

    def test_anchor_unknown_ref(self):
        with pytest.raises(CompileError, match="unknown room"):
            parse_dsl(FIXTURES / "anchor_unknown_ref.yml")

    def test_anchor_out_of_bounds(self):
        with pytest.raises(CompileError, match="out of bounds"):
            parse_dsl(FIXTURES / "anchor_oob.yml")

    def test_anchor_south(self):
        doc = parse_dsl(FIXTURES / "anchor_adjacent_east.yml")
        from mapgen.compiler import Compiler

        compiler = Compiler()
        entries = compiler.compile(doc)
        grid = entries[0].grid
        assert grid.get(7, 5) == "="


class TestDoorOffset:
    def test_door_offset_first(self):
        doc = parse_dsl(FIXTURES / "door_offset_first.yml")
        from mapgen.compiler import Compiler

        compiler = Compiler()
        entries = compiler.compile(doc)
        grid = entries[0].grid
        assert grid.get(3, 0) == "="

    def test_door_offset_last(self):
        doc = parse_dsl(FIXTURES / "door_offset_last.yml")
        from mapgen.compiler import Compiler

        compiler = Compiler()
        entries = compiler.compile(doc)
        grid = entries[0].grid
        assert grid.get(3, 5) == "="

    def test_door_position_offset_conflict(self):
        with pytest.raises(CompileError, match="position.*offset"):
            parse_dsl(FIXTURES / "door_position_offset_conflict.yml")

    def test_door_position_center_default(self):
        doc = parse_dsl(FIXTURES / "two_rooms_door.yml")
        from mapgen.compiler import Compiler

        compiler = Compiler()
        entries = compiler.compile(doc)
        grid = entries[0].grid
        assert grid.get(5, 4) == "="


@pytest.mark.parametrize("name", ["meaning_annotation", "meaning_unknown"])
def test_removed_meaning(name):
    with pytest.raises(CompileError, match="Remove 'meaning'"):
        parse_dsl(FIXTURES / f"{name}.yml")
