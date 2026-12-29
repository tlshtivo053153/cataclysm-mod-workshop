import json
from collections import Counter
from pathlib import Path

DATA = Path(__file__).parents[2] / "mods/large/money_world/data"


def test_sale_scans_and_preview():
    sales = json.loads((DATA / "eoc/sell.json").read_text())
    assert "u_run_inv_eocs" not in json.dumps(sales)
    scans = {"all": Counter(), "manual_mult": Counter(), "quote": Counter()}
    for eoc in sales:
        for action in eoc["effect"]:
            if "search_data" not in action:
                continue
            assert (action["min_radius"], action["max_radius"]) == (0, 1)
            mode = action["u_map_run_item_eocs"]
            if eoc["id"].startswith("EOC_MW_QUOTE_"):
                assert mode == "manual_mult"
                assert eoc["effect"] == [
                    {"run_eocs": "EOC_MW_START_QUOTE"},
                    action,
                    {"run_eocs": "EOC_MW_SHOW_QUOTE"},
                ]
                mode = "quote"
            scans[mode][json.dumps(action["search_data"]), tuple(action["true_eocs"])] += 1
    assert len(scans["all"]) == sum(scans["all"].values()) == 13
    assert scans["all"] == scans["manual_mult"] == scans["quote"]
    by_id = {e["id"]: e["effect"] for e in sales}
    assert by_id["EOC_MW_START_QUOTE"] == by_id["EOC_MW_ALL_MATS"][:4]
    assert by_id["EOC_MW_SHOW_QUOTE"][0] == {"math": ["u_mw_preview = 0"]}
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
                {"math": [f"u_mw_cents >= floor( {data['price']} * ( 10 - u_mw_black ) / 10 )"]},
                {"math": [f"u_mw_rank >= {data['rank']}"]},
            ]
    assert len(products) == 44
    assert not materials.intersection(products)


def test_facility_terminals():
    furniture = json.loads((DATA / "furniture/terminals.json").read_text())
    actions = json.loads((DATA / "eoc/terminals.json").read_text())
    for site, price, items in [
        ("warehouse", 6000, {"2x4": 20, "nail": 200}),
        ("security", 30000, {"armor_riot": 1, "helmet_riot": 1}),
        ("medical", 20000, {}),
        ("branch", 1200, {"bandages": 5, "crackers": 4, "jerky": 4}),
        ("atm_corner", 500, {"jerky": 2, "crackers": 2}),
        ("local_branch", 3500, {"hammer": 1, "screwdriver": 1, "pliers": 1}),
        ("drive_through", 9500, {"jack": 1, "wrench": 1}),
        ("datacenter", 18000, {"multitool": 1, "soldering_iron": 1, "heavy_battery_cell": 2}),
        ("central", 250000, {"mw_home_atm": 1}),
        ("hq", 220000, {"mw_home_atm": 1}),
    ]:
        layout = json.loads((DATA / f"mapgen/{site}.json").read_text())[0]["object"]
        symbol = "Z" if "Z" in layout["furniture"] else "S"
        (pos,) = [
            (x, y) for y, row in enumerate(layout["rows"]) for x, c in enumerate(row) if c == symbol
        ]
        assert any(
            abs(x - pos[0]) + abs(y - pos[1]) == 1
            for y, row in enumerate(layout["rows"])
            for x, c in enumerate(row)
            if c == "A"
        )
        terminal = next(f for f in furniture if f["id"] == layout["furniture"][symbol])
        (eid,) = terminal["examine_action"]["effect_on_conditions"]
        effects = next(a["effect"] for a in actions if a["id"] == eid)
        prompt = effects[-1]
        assert prompt["if"]["default"] is False
        assert f"{price}c" in prompt["if"]["u_query"]
        (sale,) = prompt["then"]
        assert {"math": [f"u_mw_cents >= {price}"]} in sale["if"]["and"]
        if "mw_home_atm" in items:
            assert {"run_eocs": "EOC_MW_REFRESH_RANK"} in effects
            assert {"math": ["u_mw_rank >= 4"]} in sale["if"]["and"]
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
    assert len(spells) == 7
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


def test_exchange_and_home_atm():
    layout = json.loads((DATA / "mapgen/exchange.json").read_text())[0]["object"]
    assert layout["furniture"]["Z"] == "f_mw_exchange"
    assert sum(row.count("Z") for row in layout["rows"]) == 1
    actions = {
        e["id"]: e["effect"]
        for file in ("sell", "terminals")
        for e in json.loads((DATA / f"eoc/{file}.json").read_text())
    }
    exchange = actions["EOC_MW_EXCHANGE_SALE"][1]
    assert exchange["search_data"] == actions["EOC_MW_SELL_JEWELRY"][1]["search_data"]
    assert actions[exchange["true_eocs"][0]][1] == {"math": ["_value = _count * 750"]}
    items = json.loads((DATA / "items/meridian.json").read_text())
    atm = next(i for i in items if i["id"] == "mw_home_atm")
    assert atm["use_action"] == {"type": "deploy_furn", "furn_type": "f_mw_atm"}


def test_banking_and_collections():
    bank = {e["id"]: e for e in json.loads((DATA / "eoc/banking.json").read_text())}
    clock = bank["EOC_MW_CLOCK"]
    assert clock["recurrence"] == 600
    raid = clock["effect"][-1]
    assert "u_is_outside" in raid["if"]["and"]
    (spawn,) = raid["then"]
    assert spawn["real_count"] == {"u_val": "mw_late"}
    assert spawn["outdoor_only"] and "false_eocs" not in spawn
    assert {"math": ["u_mw_raid = time('now') + 86400"]} in bank[spawn["true_eocs"][0]]["effect"]
    sign = json.dumps(bank["EOC_MW_SIGN"])
    pay = json.dumps(bank["EOC_MW_PAY"])
    for slot in range(1, 4):
        assert f"u_mw_due{slot} = time('now') + 1209600" in sign
        assert f"u_mw_d{slot} -= _part" in pay
    assert pay.index("d1 -=") < pay.index("d2 -=") < pay.index("d3 -=")
    assert "u_mw_total_sold" not in json.dumps(bank)


def test_passport_and_home_terminals():
    members = {e["id"]: e for e in json.loads((DATA / "eoc/members.json").read_text())}
    terminals = {e["id"]: e for e in json.loads((DATA / "eoc/terminals.json").read_text())}
    sites = members["EOC_MW_FIND"]["effect"][0]["run_eoc_selector"]
    assert len(set(sites)) == 11
    for site in sites:
        terminal = terminals[site.replace("FIND_", "")]
        assert "_visit = 1" in json.dumps(terminal)
        assert "u_mw_cents -=" not in json.dumps(members[site])
    for site in ("WAREHOUSE", "MEDICAL"):
        home = members["EOC_MW_HOME_" + site]["effect"]
        assert home == terminals["EOC_MW_" + site]["effect"][-1:]
        assert "_visit" not in json.dumps(home)
