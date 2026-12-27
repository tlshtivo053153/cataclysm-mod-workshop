import json
from itertools import product
from pathlib import Path

import pytest
import yaml
from mapgen import CompileError
from mapgen.cli import main
from mapgen.compiler import Compiler
from mapgen.parser import parse_dsl
from mapgen.template import PRESETS, TEMPLATES, load_template


def compile_map(tmp_path, entry, **options):
    source = tmp_path / "input.yml"
    source.write_text(
        yaml.safe_dump(dict(entries=[dict(om_terrain="warehouse", **entry)], **options))
    )
    compiler = Compiler()
    contexts = compiler.compile(parse_dsl(source))
    assert not contexts[0].warnings
    return compiler.emit(contexts)[0]


@pytest.mark.parametrize("template", TEMPLATES)
def test_all_slot_combinations(tmp_path, template):
    layout = load_template(template)
    slots = layout["slots"]
    default = compile_map(tmp_path, {"template": template})["object"]
    assert sum(row.count("+") for row in default["rows"]) == len(layout["doors"])
    for choices in product(PRESETS, repeat=len(slots)):
        selected = dict(zip(slots, choices, strict=True))
        obj = compile_map(tmp_path, {"template": template, "slots": selected})["object"]
        rows = obj["rows"]
        assert len(rows) == 24 and all(len(row) == 24 for row in rows)
        expected = {}
        for slot, name in selected.items():
            preset = PRESETS[name]
            if not preset:
                continue
            for x, y in slots[slot]:
                assert (x, y) not in expected
                assert default["rows"][y][x] == "."
                assert obj["furniture"][rows[y][x]] == preset["furniture"]
                expected[x, y] = preset["item"]
        items = obj.get("place_items", [])
        assert len(items) == len(expected)
        assert {(i["x"], i["y"]): i["item"] for i in items} == expected
        if not expected:
            assert obj == default
            assert "furniture" not in obj and "place_items" not in obj


def test_warehouse_golden(tmp_path):
    result = compile_map(
        tmp_path, {"template": "warehouse_small", "slots": {"storage": "medical_supplies"}}
    )
    fixture = Path(__file__).parent / "fixtures/warehouse_medical.json"
    assert result == json.loads(fixture.read_text())


@pytest.mark.parametrize(
    "entry, error",
    [
        ({"rows": ["bad"]}, "rows"),
        ({"template": "../warehouse_small"}, "Unknown template"),
        ({"template": "shop_small", "features": []}, "Unknown template keys"),
        ({"template": "single_room", "slots": []}, "mapping"),
        ({"template": "single_room", "slots": {"sales": "empty"}}, "storage"),
        ({"template": "single_room", "slots": {"storage": "meds"}}, "medical_supplies"),
    ],
)
def test_invalid_entries(tmp_path, entry, error):
    with pytest.raises(CompileError, match=error):
        compile_map(tmp_path, entry)


@pytest.mark.parametrize("options", [{"center": True}, {"canvas": {"w": 32, "h": 32}}])
def test_fixed_canvas(tmp_path, options):
    with pytest.raises(CompileError, match="24x24"):
        compile_map(tmp_path, {"template": "single_room"}, **options)


def test_discovery(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["mapgen-compile", "--list-templates"])
    assert main() == 0
    assert set(capsys.readouterr().out.split()) == {
        "single_room",
        "warehouse_small",
        "shop_small",
        "library_small",
        "workshop_small",
        "cottage_small",
        "cafe_small",
        "school_small",
        "post_office_small",
        "outdoor_store_small",
    }
    monkeypatch.setattr("sys.argv", ["mapgen-compile", "--describe", "shop_small"])
    assert main() == 0
    output = capsys.readouterr().out
    assert all(word in output for word in ("sales", "backroom", *PRESETS))


def test_explain_inline_definitions(tmp_path, monkeypatch, capsys):
    compile_map(tmp_path, {"template": "single_room", "slots": {"storage": "medical_supplies"}})
    monkeypatch.setattr(
        "sys.argv",
        ["mapgen-compile", "-i", str(tmp_path / "input.yml"), "--check-only", "--explain"],
    )
    assert main() == 0
    output = capsys.readouterr().out
    assert "M → terrain: t_floor, furniture: f_cupboard" in output
    assert "# → terrain: t_wall" in output
