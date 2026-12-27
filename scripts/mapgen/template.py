"""Expand bundled layouts into ordinary DSL entries before parsing."""

from pathlib import Path
from typing import Any

import yaml

from mapgen import CompileError

_ROOT = Path(__file__).parent
TEMPLATES = {p.stem: p for p in sorted((_ROOT / "templates").glob("*.yml"))}
PRESETS = yaml.safe_load((_ROOT / "presets/storage.yml").read_text(encoding="utf-8"))


def load_template(name: str) -> dict[str, Any]:
    if not isinstance(name, str) or name not in TEMPLATES:
        raise CompileError(f"Unknown template {name!r}. Choose from: {', '.join(TEMPLATES)}")
    layout: dict[str, Any] = yaml.safe_load(TEMPLATES[name].read_text(encoding="utf-8"))
    return layout


def expand_template(entry: dict[str, Any]) -> dict[str, Any]:
    layout = load_template(entry.get("template", ""))
    allowed = {"om_terrain", "template", "slots"}
    if extra := entry.keys() - allowed:
        raise CompileError(f"Unknown template keys {extra}. Allowed: om_terrain, template, slots")
    slots = layout.pop("slots")
    choices = entry.get("slots", {})
    if not isinstance(choices, dict):
        raise CompileError("'slots' must be a mapping")
    if unknown := choices.keys() - slots.keys():
        raise CompileError(f"Unknown slots {unknown}. Choose from: {', '.join(slots)}")

    terrain = {"#": "t_wall", ".": "t_floor", "+": "t_door_c"}
    furniture = {}
    items = []
    for slot, positions in slots.items():
        name = choices.get(slot, "empty")
        if not isinstance(name, str) or name not in PRESETS:
            raise CompileError(
                f"Unknown preset {name!r} for {slot}. Choose from: {', '.join(PRESETS)}"
            )
        preset = PRESETS[name]
        if not preset:
            continue
        char = preset["char"]
        terrain[char] = "t_floor"
        furniture[char] = preset["furniture"]
        for x, y in positions:
            layout.setdefault("global", []).append({"char": char, "x": x, "y": y})
            items.append({"item": preset["item"], "chance": preset["chance"], "x": x, "y": y})

    if furniture:
        layout.update(furniture=furniture, place_items=items)
    return dict(layout, om_terrain=entry.get("om_terrain"), fill_ter="t_grass", terrain=terrain)
