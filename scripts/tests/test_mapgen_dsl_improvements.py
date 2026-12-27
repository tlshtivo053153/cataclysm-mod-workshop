import tempfile
from pathlib import Path

import pytest
from mapgen import (
    CompileError,
)
from mapgen.compiler import Compiler
from mapgen.parser import parse_dsl


def _parse_yml(yml: str):
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yml", delete=False) as f:
        f.write(yml)
        temp_path = Path(f.name)
    try:
        return parse_dsl(temp_path)
    finally:
        temp_path.unlink()


def _compile_yml(yml: str):
    doc = _parse_yml(yml)
    compiler = Compiler()
    return compiler.compile(doc)


@pytest.mark.parametrize("field", ["inner_w", "inner_h"])
def test_reject_inner_dimensions(field):
    with pytest.raises(CompileError, match="replace inner_w/inner_h.*add 2"):
        _parse_yml(f"""
entries:
  - om_terrain: test
    rooms:
      - {{id: a, {field}: 4, w: 6, h: 6, wall: "#", floor: "."}}
""")


class TestRelativePlacement:
    def test_right_of_places_east(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "hall"
        w: 6
        h: 6
        wall: "#"
        floor: "."
      - id: "kitchen"
        right_of: "hall"
        w: 6
        h: 6
        wall: "#"
        floor: "."
"""
        doc = _parse_yml(yml)
        kitchen = doc.entries[0].rooms["kitchen"]
        assert kitchen.x == 6
        assert kitchen.y == 0

    def test_left_of_places_west(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "spacer"
        w: 6
        h: 6
        wall: "#"
        floor: "."
      - id: "hall"
        right_of: "spacer"
        gap: 6
        w: 6
        h: 6
        wall: "#"
        floor: "."
      - id: "kitchen"
        left_of: "hall"
        w: 6
        h: 2
        wall: "#"
        floor: "."
"""
        doc = _parse_yml(yml)
        kitchen = doc.entries[0].rooms["kitchen"]
        assert kitchen.x == 6
        assert kitchen.y == 0

    def test_above_places_north(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "spacer"
        w: 6
        h: 6
        wall: "#"
        floor: "."
      - id: "hall"
        below: "spacer"
        gap: 6
        w: 6
        h: 6
        wall: "#"
        floor: "."
      - id: "attic"
        above: "hall"
        w: 2
        h: 6
        wall: "#"
        floor: "."
"""
        doc = _parse_yml(yml)
        attic = doc.entries[0].rooms["attic"]
        assert attic.x == 0
        assert attic.y == 6

    def test_below_places_south(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "hall"
        w: 6
        h: 6
        wall: "#"
        floor: "."
      - id: "basement"
        below: "hall"
        w: 6
        h: 6
        wall: "#"
        floor: "."
"""
        doc = _parse_yml(yml)
        basement = doc.entries[0].rooms["basement"]
        assert basement.x == 0
        assert basement.y == 6

    def test_gap_adds_spacing(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "hall"
        w: 6
        h: 6
        wall: "#"
        floor: "."
      - id: "kitchen"
        right_of: "hall"
        gap: 2
        w: 6
        h: 6
        wall: "#"
        floor: "."
"""
        doc = _parse_yml(yml)
        kitchen = doc.entries[0].rooms["kitchen"]
        assert kitchen.x == 8

    def test_right_of_align_bottom(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "hall"
        w: 6
        h: 10
        wall: "#"
        floor: "."
      - id: "kitchen"
        right_of: "hall"
        align: "bottom"
        w: 6
        h: 4
        wall: "#"
        floor: "."
"""
        doc = _parse_yml(yml)
        kitchen = doc.entries[0].rooms["kitchen"]
        assert kitchen.x == 6
        assert kitchen.y == 6

    def test_right_of_align_center(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "hall"
        w: 6
        h: 10
        wall: "#"
        floor: "."
      - id: "kitchen"
        right_of: "hall"
        align: "center"
        w: 6
        h: 4
        wall: "#"
        floor: "."
"""
        doc = _parse_yml(yml)
        kitchen = doc.entries[0].rooms["kitchen"]
        assert kitchen.x == 6
        assert kitchen.y == 3

    def test_below_align_right(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "hall"
        w: 10
        h: 6
        wall: "#"
        floor: "."
      - id: "storage"
        below: "hall"
        align: "right"
        w: 6
        h: 4
        wall: "#"
        floor: "."
"""
        doc = _parse_yml(yml)
        storage = doc.entries[0].rooms["storage"]
        assert storage.x == 4
        assert storage.y == 6

    def test_below_align_center(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "hall"
        w: 10
        h: 6
        wall: "#"
        floor: "."
      - id: "storage"
        below: "hall"
        align: "center"
        w: 6
        h: 4
        wall: "#"
        floor: "."
"""
        doc = _parse_yml(yml)
        storage = doc.entries[0].rooms["storage"]
        assert storage.x == 2
        assert storage.y == 6

    def test_inside_align_bottom_right(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "outer"
        w: 10
        h: 10
        wall: "#"
        floor: "."
      - id: "inner"
        inside: "outer"
        align: "bottom-right"
        gap: 1
        w: 4
        h: 4
        wall: "@"
        floor: "x"
"""
        doc = _parse_yml(yml)
        inner = doc.entries[0].rooms["inner"]
        assert inner.x == 5
        assert inner.y == 5

    def test_inside_align_center(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "outer"
        w: 10
        h: 10
        wall: "#"
        floor: "."
      - id: "inner"
        inside: "outer"
        align: "center"
        w: 4
        h: 4
        wall: "@"
        floor: "x"
"""
        doc = _parse_yml(yml)
        inner = doc.entries[0].rooms["inner"]
        assert inner.x == 3
        assert inner.y == 3

    def test_error_x_y_rejected(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "hall"
        w: 6
        h: 6
        wall: "#"
        floor: "."
      - id: "kitchen"
        right_of: "hall"
        x: 5
        y: 3
        w: 6
        h: 6
        wall: "#"
        floor: "."
"""
        with pytest.raises(CompileError, match="x/y absolute coordinates are no longer supported"):
            _parse_yml(yml)

    def test_error_place_dict_rejected(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "hall"
        w: 6
        h: 6
        wall: "#"
        floor: "."
      - id: "kitchen"
        right_of: "hall"
        place:
          relative_to: "hall"
          side: "east"
        w: 6
        h: 6
        wall: "#"
        floor: "."
"""
        with pytest.raises(CompileError, match="'place' dict is no longer supported"):
            _parse_yml(yml)

    def test_error_multiple_targets(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "hall"
        w: 6
        h: 6
        wall: "#"
        floor: "."
      - id: "kitchen"
        right_of: "hall"
        left_of: "hall"
        w: 6
        h: 6
        wall: "#"
        floor: "."
"""
        with pytest.raises(CompileError, match="multiple placement targets"):
            _parse_yml(yml)

    def test_error_invalid_align(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "hall"
        w: 6
        h: 6
        wall: "#"
        floor: "."
      - id: "kitchen"
        right_of: "hall"
        align: "zigzag"
        w: 6
        h: 6
        wall: "#"
        floor: "."
"""
        with pytest.raises(CompileError, match="align.*must be"):
            _parse_yml(yml)

    def test_error_align_right_for_horizontal(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "hall"
        w: 6
        h: 6
        wall: "#"
        floor: "."
      - id: "kitchen"
        right_of: "hall"
        align: "right"
        w: 6
        h: 6
        wall: "#"
        floor: "."
"""
        with pytest.raises(CompileError, match="align.*right_of.*must be top, bottom, or center"):
            _parse_yml(yml)

    def test_error_align_top_for_vertical(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "hall"
        w: 6
        h: 6
        wall: "#"
        floor: "."
      - id: "storage"
        below: "hall"
        align: "top"
        w: 6
        h: 6
        wall: "#"
        floor: "."
"""
        with pytest.raises(CompileError, match="align.*below.*must be left, right, or center"):
            _parse_yml(yml)

    def test_error_unknown_reference(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "hall"
        w: 6
        h: 6
        wall: "#"
        floor: "."
      - id: "kitchen"
        right_of: "nonexistent"
        w: 6
        h: 6
        wall: "#"
        floor: "."
"""
        with pytest.raises(CompileError, match="references unknown room"):
            _parse_yml(yml)


class TestLayoutGrid:
    def test_simple_1x2_layout(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    canvas:
      cols: [8, 8]
      rows: [8]
    layout:
      - [hall, kitchen]
    rooms:
      - id: hall
        w: 8
        h: 8
        wall: "#"
        floor: "."
      - id: kitchen
        w: 8
        h: 8
        wall: "#"
        floor: "="
"""
        doc = _parse_yml(yml)
        rooms = doc.entries[0].rooms
        assert rooms["hall"].x == 0
        assert rooms["hall"].y == 0
        assert rooms["hall"].w == 8
        assert rooms["hall"].h == 8
        assert rooms["kitchen"].x == 8
        assert rooms["kitchen"].y == 0
        assert rooms["kitchen"].w == 8
        assert rooms["kitchen"].h == 8

    def test_2x2_layout(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    canvas:
      cols: [8, 8]
      rows: [6, 6]
    layout:
      - [hall, kitchen]
      - [closet, bathroom]
    rooms:
      - id: hall
        w: 8
        h: 6
        wall: "#"
        floor: "."
      - id: kitchen
        w: 8
        h: 6
        wall: "#"
        floor: "="
      - id: closet
        w: 8
        h: 6
        wall: "#"
        floor: ","
      - id: bathroom
        w: 8
        h: 6
        wall: "#"
        floor: "o"
"""
        doc = _parse_yml(yml)
        rooms = doc.entries[0].rooms
        assert rooms["hall"].x == 0
        assert rooms["hall"].y == 0
        assert rooms["hall"].w == 8
        assert rooms["hall"].h == 6
        assert rooms["kitchen"].x == 8
        assert rooms["kitchen"].y == 0
        assert rooms["kitchen"].w == 8
        assert rooms["kitchen"].h == 6
        assert rooms["closet"].x == 0
        assert rooms["closet"].y == 6
        assert rooms["closet"].w == 8
        assert rooms["closet"].h == 6
        assert rooms["bathroom"].x == 8
        assert rooms["bathroom"].y == 6
        assert rooms["bathroom"].w == 8
        assert rooms["bathroom"].h == 6

    def test_span_merged_cells(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    canvas:
      cols: [8, 8, 8]
      rows: [6, 6]
    layout:
      - [hall, hall, storage]
      - [kitchen, living, storage]
    rooms:
      - id: hall
        w: 16
        h: 6
        wall: "#"
        floor: "."
      - id: storage
        w: 8
        h: 12
        wall: "#"
        floor: "="
      - id: kitchen
        w: 8
        h: 6
        wall: "#"
        floor: ","
      - id: living
        w: 8
        h: 6
        wall: "#"
        floor: "o"
"""
        doc = _parse_yml(yml)
        rooms = doc.entries[0].rooms
        assert rooms["hall"].x == 0
        assert rooms["hall"].y == 0
        assert rooms["hall"].w == 16
        assert rooms["hall"].h == 6
        assert rooms["storage"].x == 16
        assert rooms["storage"].y == 0
        assert rooms["storage"].w == 8
        assert rooms["storage"].h == 12
        assert rooms["kitchen"].x == 0
        assert rooms["kitchen"].y == 6
        assert rooms["kitchen"].w == 8
        assert rooms["kitchen"].h == 6
        assert rooms["living"].x == 8
        assert rooms["living"].y == 6
        assert rooms["living"].w == 8
        assert rooms["living"].h == 6

    def test_layout_room_can_omit_size(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    canvas:
      cols: [6, 6]
      rows: [6]
    layout:
      - [a, b]
    rooms:
      - id: a
        wall: "#"
        floor: "."
      - id: b
        wall: "="
        floor: ","
"""
        doc = _parse_yml(yml)
        rooms = doc.entries[0].rooms
        assert rooms["a"].w == 6
        assert rooms["a"].h == 6
        assert rooms["b"].w == 6
        assert rooms["b"].h == 6

    def test_error_layout_cell_unknown_room(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    canvas:
      cols: [8, 8]
      rows: [8]
    layout:
      - [hall, nonexistent]
    rooms:
      - id: hall
        w: 8
        h: 8
        wall: "#"
        floor: "."
"""
        with pytest.raises(CompileError, match="references unknown room.*nonexistent"):
            _parse_yml(yml)

    def test_error_room_not_in_layout(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    canvas:
      cols: [8]
      rows: [8]
    layout:
      - [hall]
    rooms:
      - id: hall
        w: 8
        h: 8
        wall: "#"
        floor: "."
      - id: forgotten
        w: 8
        h: 8
        wall: "#"
        floor: "."
"""
        with pytest.raises(CompileError, match="not placed in layout"):
            _parse_yml(yml)

    def test_error_layout_dimensions_mismatch(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    canvas:
      cols: [8, 8, 8]
      rows: [8]
    layout:
      - [hall, kitchen]
    rooms:
      - id: hall
        w: 8
        h: 8
        wall: "#"
        floor: "."
      - id: kitchen
        w: 8
        h: 8
        wall: "#"
        floor: "."
"""
        with pytest.raises(CompileError, match="has 2 cells.*3 columns"):
            _parse_yml(yml)

    def test_error_layout_exceeds_canvas(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    canvas:
      cols: [20, 20]
      rows: [20]
    layout:
      - [hall, kitchen]
    rooms:
      - id: hall
        wall: "#"
        floor: "."
      - id: kitchen
        wall: "#"
        floor: "."
"""
        with pytest.raises(CompileError, match="exceeds mapgen canvas"):
            _parse_yml(yml)

    def test_error_conflicting_w_with_layout_computed(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    canvas:
      cols: [8]
      rows: [8]
    layout:
      - [hall]
    rooms:
      - id: hall
        w: 10
        h: 8
        wall: "#"
        floor: "."
"""
        with pytest.raises(CompileError, match="specified w=10 conflicts with layout-computed"):
            _parse_yml(yml)

    def test_error_one_sided_w_mismatch(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    canvas:
      cols: [8]
      rows: [8]
    layout:
      - [hall]
    rooms:
      - id: hall
        w: 5
        wall: "#"
        floor: "."
"""
        with pytest.raises(CompileError, match="specified w=5 conflicts with layout-computed"):
            _parse_yml(yml)

    def test_error_one_sided_h_mismatch(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    canvas:
      cols: [8]
      rows: [8]
    layout:
      - [hall]
    rooms:
      - id: hall
        h: 5
        wall: "#"
        floor: "."
"""
        with pytest.raises(CompileError, match="specified h=5 conflicts with layout-computed"):
            _parse_yml(yml)

    def test_error_negative_w_with_layout(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    canvas:
      cols: [8]
      rows: [8]
    layout:
      - [hall]
    rooms:
      - id: hall
        w: -1
        wall: "#"
        floor: "."
"""
        with pytest.raises(CompileError, match="specified w=-1 conflicts with layout-computed"):
            _parse_yml(yml)

    def test_layout_compiles_to_valid_grid(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    canvas:
      cols: [6, 6]
      rows: [6]
    layout:
      - [hall, kitchen]
    rooms:
      - id: hall
        w: 6
        h: 6
        wall: "#"
        floor: "."
      - id: kitchen
        w: 6
        h: 6
        wall: "#"
        floor: "="
"""
        entries = _compile_yml(yml)
        assert len(entries) == 1
        grid = entries[0].grid
        assert grid.get(0, 0) == "#"
        assert grid.get(1, 1) == "."
        assert grid.get(6, 0) == "#"
        assert grid.get(7, 1) == "="


class TestCombinedFeatures:
    def test_right_of_with_explicit_doors(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    doors: [{from: hall, to: kitchen, char: "="}]
    rooms:
      - id: "hall"
        w: 6
        h: 6
        wall: "#"
        floor: "."
      - id: "kitchen"
        right_of: "hall"
        w: 6
        h: 6
        wall: "#"
        floor: ","
"""
        entries = _compile_yml(yml)
        grid = entries[0].grid
        assert grid.get(5, 3) == "="

    def test_layout_with_explicit_doors_and_features(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    doors: [{from: hall, to: kitchen, char: "="}]
    canvas:
      cols: [6, 6]
      rows: [6]
    layout:
      - [hall, kitchen]
    rooms:
      - id: hall
        w: 6
        h: 6
        wall: "#"
        floor: "."
      - id: kitchen
        w: 6
        h: 6
        wall: "#"
        floor: ","
    features:
      - room: kitchen
        tiles:
          - char: "H"
            x: 1
            y: 1
"""
        entries = _compile_yml(yml)
        grid = entries[0].grid
        assert grid.get(5, 3) == "="
        assert grid.get(7, 1) == "H"

    def test_vertical_adjacent_explicit_doors(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    doors: [{from: top, to: bottom, char: "="}]
    rooms:
      - id: "top"
        w: 6
        h: 6
        wall: "#"
        floor: "."
      - id: "bottom"
        below: "top"
        w: 6
        h: 6
        wall: "#"
        floor: "."
"""
        entries = _compile_yml(yml)
        grid = entries[0].grid
        assert grid.get(3, 5) == "="

    def test_gap_preserves_empty_space(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "left"
        w: 4
        h: 6
        wall: "#"
        floor: "."
      - id: "right"
        right_of: "left"
        gap: 2
        w: 4
        h: 6
        wall: "#"
        floor: "."
"""
        entries = _compile_yml(yml)
        grid = entries[0].grid
        assert grid.get(2, 3) == "."
        assert grid.get(5, 3) == " "

    def test_contained_room_without_doors(self):
        yml = """\
entries:
  - om_terrain: "test"
    fill_ter: "t_floor"
    rooms:
      - id: "outer"
        w: 10
        h: 10
        wall: "#"
        floor: "."
      - id: "inner"
        inside: "outer"
        gap: 2
        w: 4
        h: 4
        wall: "#"
        floor: "."
    doors: []
"""
        entries = _compile_yml(yml)
        grid = entries[0].grid
        chars = grid.collect_used_chars(fill_char=" ")
        assert "+" not in chars


class TestStairMismatch:
    def test_reverse_up_down_mismatch(self):
        from mapgen import EntryContext
        from mapgen.grid import Grid
        from mapgen.stairs import validate_stairs

        upper = EntryContext("top", "t_floor", [], Grid(5, 5), {}, [])
        upper.grid.place(1, 1, "<")
        upper.stair_positions = {(1, 1)}
        lower = EntryContext("bottom", "t_floor", [], Grid(5, 5), {}, [])
        lower.grid.place(2, 2, ">")
        lower.stair_positions = {(2, 2)}
        assert validate_stairs([upper, lower]) != []

    def test_ladder_mismatch(self):
        from mapgen import EntryContext
        from mapgen.grid import Grid
        from mapgen.stairs import validate_stairs

        upper = EntryContext("top", "t_floor", [], Grid(5, 5), {}, [])
        upper.grid.place(1, 1, "*")
        upper.stair_positions = {(1, 1)}
        lower = EntryContext("bottom", "t_floor", [], Grid(5, 5), {}, [])
        lower.grid.place(3, 3, "*")
        lower.stair_positions = {(3, 3)}
        assert validate_stairs([upper, lower]) != []
