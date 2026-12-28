import json
from collections import Counter
from pathlib import Path

DATA = Path(__file__).parents[2] / "mods/large/money_world/data"


def test_sale_scans_and_preview():
    sales = json.loads((DATA / "eoc/sell.json").read_text())
    scans = {"all": Counter(), "manual_mult": Counter()}
    for eoc in sales:
        for action in eoc["effect"]:
            if "search_data" not in action:
                continue
            source = "u_run_inv_eocs" if "u_run_inv_eocs" in action else "u_map_run_item_eocs"
            if source == "u_map_run_item_eocs":
                assert (action["min_radius"], action["max_radius"]) == (0, 1)
            scans[action[source]][
                source, json.dumps(action["search_data"]), tuple(action["true_eocs"])
            ] += 1
    assert len(scans["all"]) == 14
    assert scans["all"] == scans["manual_mult"]
    settle = next(e for e in sales if e["id"] == "EOC_MW_SETTLE")["effect"][0]
    assert settle["if"] == {"math": ["u_mw_preview == 1"]}
    assert settle["then"] == [
        {"math": ["u_mw_quote += _value"]},
        {"math": ["u_mw_fee += _gross - _value"]},
    ]


def test_catalog_prices_and_resale():
    materials = {x["id"] for x in json.loads((DATA / "items/sell_tiers.json").read_text())}
    assert len(materials) == 80
    products = set()
    for eoc in json.loads((DATA / "eoc/shop.json").read_text()):
        menu = eoc["effect"][0]
        for index, entry in enumerate(menu.get("run_eoc_selector", [])):
            if isinstance(entry, str):
                continue
            data = entry["effect"]["variables"]
            products.add(data["item_id"])
            assert f"{data['price']}c" in menu["names"][index]
            assert entry["condition"]["and"] == [
                {"math": [f"u_mw_cents >= {data['price']}"]},
                {"math": [f"u_mw_rank >= {data['rank']}"]},
            ]
    assert len(products) == 41
    assert not materials.intersection(products)
