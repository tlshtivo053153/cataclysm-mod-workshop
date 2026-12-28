import json
from collections import Counter
from pathlib import Path

DATA = Path(__file__).parents[2] / "mods/large/money_world/data"


def test_sale_scans_and_preview():
    sales = json.loads((DATA / "eoc/sell.json").read_text())
    assert "u_run_inv_eocs" not in json.dumps(sales)
    scans = {"all": Counter(), "manual_mult": Counter()}
    for eoc in sales:
        for action in eoc["effect"]:
            if "search_data" not in action:
                continue
            assert (action["min_radius"], action["max_radius"]) == (0, 1)
            scans[action["u_map_run_item_eocs"]][
                json.dumps(action["search_data"]), tuple(action["true_eocs"])
            ] += 1
    assert len(scans["all"]) == sum(scans["all"].values()) == 7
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


def test_facility_terminals():
    furniture = json.loads((DATA / "furniture/terminals.json").read_text())
    actions = json.loads((DATA / "eoc/terminals.json").read_text())
    for site, price, items in [
        ("warehouse", 6000, {"2x4": 20, "nail": 200}),
        ("security", 30000, {"armor_riot": 1, "helmet_riot": 1}),
        ("medical", 20000, {}),
    ]:
        layout = json.loads((DATA / f"mapgen/{site}.json").read_text())[0]["object"]
        assert sum(row.count("S") for row in layout["rows"]) == 1
        assert any("SA" in row or "AS" in row for row in layout["rows"])
        terminal = next(f for f in furniture if f["id"] == layout["furniture"]["S"])
        (eid,) = terminal["examine_action"]["effect_on_conditions"]
        (prompt,) = next(a["effect"] for a in actions if a["id"] == eid)
        assert prompt["if"]["default"] is False
        assert f"{price}c" in prompt["if"]["u_query"]
        (sale,) = prompt["then"]
        assert {"math": [f"u_mw_cents >= {price}"]} in sale["if"]["and"]
        effects = sale["then"]
        assert effects.count({"math": [f"u_mw_cents -= {price}"]}) == 1
        assert {e["u_spawn_item"]: e["count"] for e in effects if "u_spawn_item" in e} == items
        if site == "medical":
            assert {"math": ["u_pain() > 0"]} in sale["if"]["and"][1]["or"]
            assert {"math": ["u_pain() = 0"]} in effects


def test_lease_conditions_and_warnings():
    shop = {e["id"]: e for e in json.loads((DATA / "eoc/shop.json").read_text())}
    spells = json.loads((DATA / "spells/leases.json").read_text())
    warning = "EOC_MW_LEASE_WARNING"
    assert "<context_val:lease_name>" in shop[warning]["effect"][0]["u_message"]
    assert len(spells) == 5
    for spell in spells:
        item = spell["effect_str"]
        buy = "EOC_MW_BUY_" + item.removeprefix("mw_lease_").upper()
        conditions = shop[buy]["condition"]["and"]
        assert conditions[2:] == (
            [{"not": {"u_is_wearing": item}}] if item == "mw_lease_plate" else []
        )
        cast = shop[buy]["effect"][1]
        assert cast["u_cast_spell"]["id"] == spell["id"]
        success = shop[cast["true_eocs"][0]]["effect"]
        (notice,) = [action for action in success if action.get("run_eocs") == warning]
        assert notice["variables"]["lease_name"] in success[0]["u_message"]
        assert spell["min_duration"] == spell["max_duration"]
        assert notice["time_in_future"] == f"{spell['min_duration'] // 6000 - 30} minutes"
        assert warning not in json.dumps(shop[cast["false_eocs"][0]])
