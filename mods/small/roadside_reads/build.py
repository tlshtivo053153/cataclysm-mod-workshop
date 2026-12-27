"""Generate the furnished cafe and its matching roof."""

import json
from pathlib import Path

from mapgen.compiler import Compiler
from mapgen.parser import parse_dsl

root = Path(__file__).parent
compiler = Compiler()
(cafe,) = compiler.emit(compiler.compile(parse_dsl(root / "cafe.yml")))
obj = cafe["object"]
rows = [list(row) for row in obj["rows"]]
assert rows[4][12] == "+" and rows[18][19] == "#"
for y, row in enumerate(rows):
    for x, char in enumerate(row):
        if obj["furniture"].get(char) == "f_table":
            assert row[x - 1] == "."
            row[x - 1] = "c"
    if y in (8, 12):
        assert row[4] == row[19] == "#"
        row[4] = row[19] = "w"
obj["rows"] = ["".join(row) for row in rows]
obj["terrain"].update(c="t_floor", w="t_window_domestic")
obj["furniture"]["c"] = "f_chair"
obj["place_zones"] = [
    {"type": "ZONE_START_POINT", "faction": "your_followers", "x": [8, 15], "y": [5, 6]}
]
roof = {
    "type": "mapgen",
    "om_terrain": "roadside_reads_roof",
    "object": {
        "fill_ter": "t_open_air",
        "set": [{"square": "terrain", "id": "t_flat_roof", "x": 4, "y": 4, "x2": 19, "y2": 18}],
    },
}
(root / "data/mapgen.json").write_text(json.dumps([cafe, roof], indent=2) + "\n")
