import json
import math
import re
from collections import Counter
from pathlib import Path

DATA = Path(__file__).parents[2] / "mods/large/fiscadris/data"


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
            if eoc["id"].startswith("EOC_FSC_QUOTE_"):
                assert mode == "manual_mult"
                assert eoc["effect"] == [
                    {"run_eocs": "EOC_FSC_START_QUOTE"},
                    action,
                    {"run_eocs": "EOC_FSC_SHOW_QUOTE"},
                ]
                mode = "quote"
            scans[mode][json.dumps(action["search_data"]), tuple(action["true_eocs"])] += 1
    assert len(scans["all"]) == sum(scans["all"].values()) == 13
    assert scans["all"] == scans["manual_mult"] == scans["quote"]
    by_id = {e["id"]: e["effect"] for e in sales}
    assert by_id["EOC_FSC_START_QUOTE"] == by_id["EOC_FSC_ALL_MATS"][:4]
    assert by_id["EOC_FSC_SHOW_QUOTE"][0] == {"math": ["u_fsc_preview = 0"]}
    settle = next(e for e in sales if e["id"] == "EOC_FSC_SETTLE")["effect"][0]
    assert settle["if"] == {"math": ["u_fsc_preview == 1"]}
    assert settle["then"] == [
        {"math": ["u_fsc_quote += _value"]},
        {"math": ["u_fsc_fee += _gross - _value"]},
    ]


def test_catalog_prices_and_resale():
    materials = {x["id"] for x in json.loads((DATA / "items/sell_tiers.json").read_text())}
    assert len(materials) == 120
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
                {"math": [f"u_fsc_cents >= floor( {data['price']} * ( 10 - u_fsc_black ) / 10 )"]},
                {"math": [f"u_fsc_rank >= {data['rank']}"]},
            ]
    assert len(products) == 95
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
        ("central", 250000, {"fsc_home_atm": 1}),
        ("hq", 220000, {"fsc_home_atm": 1}),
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
        assert {"math": [f"u_fsc_cents >= {price}"]} in sale["if"]["and"]
        if "fsc_home_atm" in items:
            assert {"run_eocs": "EOC_FSC_REFRESH_RANK"} in effects
            assert {"math": ["u_fsc_rank >= 4"]} in sale["if"]["and"]
        effects = sale["then"]
        assert effects.count({"math": [f"u_fsc_cents -= {price}"]}) == 1
        assert {e["u_spawn_item"]: e["count"] for e in effects if "u_spawn_item" in e} == items
        if site == "medical":
            assert {"math": ["u_pain() > 0"]} in sale["if"]["and"][1]["or"]
            assert {"math": ["u_pain() = 0"]} in effects


def test_lease_conditions_and_warnings():
    shop = {e["id"]: e for e in json.loads((DATA / "eoc/shop.json").read_text())}
    spells = json.loads((DATA / "spells/leases.json").read_text())
    warning = "EOC_FSC_LEASE_WARNING"
    assert "<context_val:lease_name>" in shop[warning]["effect"][0]["u_message"]
    assert len(spells) == 15
    for spell in spells:
        item = spell["effect_str"]
        buy = "EOC_FSC_BUY_" + item.removeprefix("fsc_lease_").upper()
        conditions = shop[buy]["condition"]["and"]
        assert conditions[2:] == (
            [{"not": {"u_is_wearing": item}}] if item == "fsc_lease_plate" else []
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
    assert layout["furniture"]["Z"] == "f_fsc_exchange"
    assert sum(row.count("Z") for row in layout["rows"]) == 1
    actions = {
        e["id"]: e["effect"]
        for file in ("sell", "terminals")
        for e in json.loads((DATA / f"eoc/{file}.json").read_text())
    }
    exchange = actions["EOC_FSC_EXCHANGE_SALE"][1]
    assert exchange["search_data"] == actions["EOC_FSC_SELL_JEWELRY"][1]["search_data"]
    assert actions[exchange["true_eocs"][0]][1] == {"math": ["_value = _count * 750"]}
    items = json.loads((DATA / "items/fiscadris.json").read_text())
    atm = next(i for i in items if i["id"] == "fsc_home_atm")
    assert atm["use_action"] == {"type": "deploy_furn", "furn_type": "f_fsc_atm"}


def test_banking_and_collections():
    bank = {e["id"]: e for e in json.loads((DATA / "eoc/banking.json").read_text())}
    clock = bank["EOC_FSC_CLOCK"]
    assert clock["recurrence"] == 600
    raid = clock["effect"][-1]
    assert "u_is_outside" in raid["if"]["and"]
    guard, heavy = raid["then"]
    (standard,) = heavy["else"]
    assert guard["if"] == {"math": ["_armed == 1"]}
    assert clock["effect"][-2]["math"] == [
        "_armed = u_fsc_hours1 <= -336 ? ( time('now') >= u_fsc_armed_after ? 1 : 0 ) : 0"
    ]
    assert heavy["if"] == {"math": ["u_fsc_hours1 <= -168"]}
    assert standard["if"] == {"math": ["u_fsc_hours1 <= -72"]}
    for node, branch, variant in [
        (standard, "else", "tracker"),
        (standard, "then", "interceptor"),
        (heavy, "then", "shield"),
    ]:
        choice = node[branch][0]
        assert choice["if"] == {"math": ["_variant == 0"]}
        assert choice["else"] == [dict(choice["then"][0], u_spawn_monster="mon_fsc_" + variant)]
        node[branch] = choice["then"]
    for spawn, robot in [
        (standard["else"][0], "collector_light"),
        (standard["then"][0], "collector"),
        (heavy["then"][0], "collector_heavy"),
        (guard["then"][0], "guard"),
    ]:
        assert spawn["u_spawn_monster"] == "mon_fsc_" + robot
        assert (spawn["min_radius"], spawn["max_radius"]) == (
            (35, 45) if robot == "guard" else (15, 25)
        )
        assert spawn["outdoor_only"] and "false_eocs" not in spawn
        assert spawn["true_eocs"] == ["EOC_FSC_RAID"]
    assert guard["then"][0]["real_count"] == 1
    assert standard["else"][0]["real_count"] == {"u_val": "fsc_late"}
    assert standard["then"][0]["real_count"] == {"u_val": "fsc_late"}
    assert heavy["then"][0]["real_count"] == {
        "math": ["_armed == 1 ? max( 1, u_fsc_late - 1 ) : u_fsc_late"]
    }
    success = bank["EOC_FSC_RAID"]
    assert success["condition"] == {"math": ["u_fsc_raid <= time('now')"]}
    assert {"math": ["u_fsc_raid = time('now') + 86400"]} in success["effect"]
    sign = json.dumps(bank["EOC_FSC_SIGN"])
    pay = json.dumps(bank["EOC_FSC_PAY"])
    for slot in range(1, 4):
        assert f"u_fsc_due{slot} = time('now') + 1209600" in sign
        assert f"u_fsc_d{slot} -= _part" in pay
    assert pay.index("d1 -=") < pay.index("d2 -=") < pay.index("d3 -=")
    assert "u_fsc_total_sold" not in json.dumps(bank)


def test_collection_time_boundaries():
    bank = {e["id"]: e for e in json.loads((DATA / "eoc/banking.json").read_text())}
    clock = bank["EOC_FSC_CLOCK"]["effect"]
    guard, heavy = clock[-1]["then"]
    expressions = [
        heavy["else"][0]["if"]["math"][0],
        heavy["if"]["math"][0],
        clock[-2]["math"][0],
    ]
    thresholds = []
    for expression in expressions:
        match = re.search(r"u_fsc_hours1 <= (-[0-9]+)", expression)
        assert match
        thresholds.append(int(match[1]))
    assert guard["if"] == {"math": ["_armed == 1"]}
    for stage, days in enumerate((3, 7, 14), start=1):
        for offset in (-1, 0, 1):
            remaining = math.ceil(-(days * 86400 + offset) / 3600)
            assert sum(remaining <= limit for limit in thresholds) == stage - (offset < 0)


def test_collection_warnings_and_cooldown():
    bank = {e["id"]: e for e in json.loads((DATA / "eoc/banking.json").read_text())}
    ledger = bank["EOC_FSC_LEDGER"]["effect"]
    assert {
        "math": ["u_fsc_hours1 = u_fsc_d1 > 0 ? ceil( ( u_fsc_due1 - time('now') ) / 3600 ) : 0"]
    } in ledger
    assert {
        "math": [
            "u_fsc_stage = u_fsc_hours1 <= -312 ? 3 : ( u_fsc_hours1 <= -144 ? 2 : ( u_fsc_hours1 <= -48 ? 1 : 0 ) )"
        ]
    } in ledger
    assert {"math": ["u_fsc_notified = min( u_fsc_notified, u_fsc_stage )"]} in ledger
    clock = bank["EOC_FSC_CLOCK"]["effect"]
    notice = clock[-3]
    assert notice["if"] == {"math": ["u_fsc_stage > u_fsc_notified"]}
    assert notice["then"][0] == {"math": ["u_fsc_notified = u_fsc_stage"]}
    assert notice["then"][-1]["then"][0] == {"math": ["u_fsc_armed_after = time('now') + 86400"]}
    # Clearing arrears between two due dates must preserve the previous raid's cooldown.
    assert json.dumps(bank).count("u_fsc_raid = ") == 1
    assert "u_fsc_raid <= time('now')" in json.dumps(clock[-1]["if"])
    pay = bank["EOC_FSC_PAY"]["effect"]
    shift = next(a for a in pay if a.get("if") == {"math": ["u_fsc_d1 == 0"]})
    assert {"math": ["u_fsc_due1 = u_fsc_due2"]} in shift["then"]
    assert pay[-1] == {"run_eocs": "EOC_FSC_LEDGER"}
    robots = {r["id"]: r for r in json.loads((DATA / "collectors.json").read_text())}
    assert "DROPS_AMMO" in robots["mon_fsc_guard"]["delete"]["flags"]


def test_passport_and_home_terminals():
    members = {e["id"]: e for e in json.loads((DATA / "eoc/members.json").read_text())}
    terminals = {e["id"]: e for e in json.loads((DATA / "eoc/terminals.json").read_text())}
    sites = members["EOC_FSC_FIND"]["effect"][0]["run_eoc_selector"]
    assert len(set(sites)) == 11
    for site in sites:
        terminal = terminals[site.replace("FIND_", "")]
        assert "_visit = 1" in json.dumps(terminal)
        assert "u_fsc_cents -=" not in json.dumps(members[site])
    for site in ("WAREHOUSE", "MEDICAL"):
        home = members["EOC_FSC_HOME_" + site]["effect"]
        if site == "WAREHOUSE":
            assert home[0]["run_eoc_selector"] == [
                "EOC_FSC_HOME_SUPPLIES",
                "EOC_FSC_AMMO_EXCHANGE",
                "EOC_FSC_BOX_HOME",
            ]
            home = members["EOC_FSC_HOME_SUPPLIES"]["effect"]
        assert home == terminals["EOC_FSC_" + site]["effect"][-1:]
        assert "_visit" not in json.dumps(home)


def test_ammo_exchange():
    items = json.loads((DATA / "items/ammo.json").read_text())
    actions = {
        e["id"]: e["effect"][0] for e in json.loads((DATA / "eoc/ammo_exchange.json").read_text())
    }
    menu = actions["EOC_FSC_AMMO_EXCHANGE"]
    bases = ["9mm", "223", "556", "shot_00", "shot_slug", "22_lr"]
    bases += [
        "357mag_fmj",
        "10mm_fmj",
        "57mm",
        "3006",
        "308",
        "45_acp",
        "38_special",
        "40sw",
        "50bmg",
    ]
    assert [item["copy-from"] for item in items] == bases
    assert len(menu["run_eoc_selector"]) == len(menu["names"]) == len(bases)
    sales = (DATA / "eoc/sell.json").read_text()
    for item, entry in zip(items, menu["run_eoc_selector"], strict=True):
        scan = actions[entry]
        assert (scan["min_radius"], scan["max_radius"]) == (0, 1)
        assert scan["u_map_run_item_eocs"] == "manual_mult"
        assert scan["search_data"][0]["id"] == [item["copy-from"]]
        assert "MISSION_ITEM" in scan["search_data"][0]["excluded_flags"]
        confirm = actions[scan["true_eocs"][0]]
        assert confirm["if"]["default"] is False
        assert confirm["then"] == [{"transform_item": item["id"]}]
        assert item["id"] == "fsc_ammo_" + item["copy-from"]
        assert item["id"] not in sales
        assert {"TRADER_AVOID", "NO_SALVAGE"} <= set(item["extend"]["flags"])
    shop = json.loads((DATA / "eoc/shop.json").read_text())
    offers = {
        offer["id"]: offer["effect"]["variables"]
        for action in shop
        for offer in action["effect"][0].get("run_eoc_selector", [])
        if isinstance(offer, dict)
    }
    upgrades = {x["id"]: x for x in json.loads((DATA / "items/ammo_plus.json").read_text())}
    for base, price, count in [("9mm", "3000", "50"), ("223", "3600", "30")]:
        offer = offers["EOC_FSC_BUY_" + base]
        assert (offer["item_id"], offer["price"], offer["count"]) == (
            "fsc_ammo_" + base,
            price,
            count,
        )
        plus = offers["EOC_FSC_BUY_" + base + "_plus"]
        assert plus["count"] == count
        assert int(plus["price"]) == int(price) * 2

    consumables = next(e for e in shop if e["id"] == "EOC_FSC_SHOP_CONS")["effect"][0]
    size = len(consumables["run_eoc_selector"])
    assert size == len(consumables["names"]) == len(consumables["descriptions"])
    assert size == len(consumables["keys"]) == len(set(consumables["keys"]))
    assert len(upgrades) == len(bases)
    boosts = [13, 20, 18, 30, 25, 6, 17, 14, 10, 30, 31, 14, 11, 15, 66]
    for base, boost in zip(bases, boosts, strict=True):
        plus = offers["EOC_FSC_BUY_" + base + "_plus"]
        item = upgrades[plus["item_id"]]
        assert item["copy-from"] == "fsc_ammo_" + base
        assert item["id"] not in sales
        damage = item["relative"]["damage"]
        assert damage["amount"] == boost
        assert damage["armor_penetration"] == 6
    pellets = upgrades["fsc_ammo_shot_00_plus"]["shot_damage"]
    assert (pellets["amount"], pellets["armor_penetration"]) == (23, 6)


def test_resource_box():
    actions = {e["id"]: e["effect"] for e in json.loads((DATA / "eoc/box.json").read_text())}
    deposits = actions["EOC_FSC_BOX_IN"][0]["run_eoc_selector"]
    withdrawals = actions["EOC_FSC_BOX_OUT"][0]["run_eoc_selector"]
    assert len(deposits) == len(set(deposits)) == 60
    for deposit, withdrawal in zip(deposits, withdrawals, strict=True):
        before, scan, after, _ = actions[deposit]
        source = scan["search_data"][0]
        (item,) = source["id"]
        assert {"MISSION_ITEM", "TRADER_AVOID", "NO_SALVAGE"} <= set(source["excluded_flags"])
        assert scan["u_map_run_item_eocs"] == "manual_mult"
        assert (scan["min_radius"], scan["max_radius"]) == (0, 1)
        assert actions[withdrawal][0] == before == {"math": ["u_fsc_box_work = u_fsc_box_" + item]}
        assert (
            actions[withdrawal][-1]
            == after
            == {"math": ["u_fsc_box_" + item + " = u_fsc_box_work"]}
        )
        assert actions[withdrawal][2]["variables"]["resource"] == item
    assert actions["EOC_FSC_BOX"][1]["if"] == {"math": ["u_fsc_branch == 1"]}


def test_reserve_vault():
    floors = json.loads((DATA / "mapgen/reserve.json").read_text())
    buildings = json.loads((DATA / "overmap/city_building.json").read_text())
    vault = next(b for b in buildings if b["id"] == "fsc_site_reserve")
    assert len(floors) == len(vault["overmaps"]) == 4
    down = set()
    for depth, floor in enumerate(floors):
        assert vault["overmaps"][depth] == {
            "point": [0, 0, -depth],
            "overmap": floor["om_terrain"] + "_north",
        }
        layout = floor["object"]
        rows = layout["rows"]
        assert len(rows) == 24 and all(len(row) == 24 for row in rows)
        tiles = {(x, y): c for y, row in enumerate(rows) for x, c in enumerate(row)}
        assert {p for p, c in tiles.items() if c == "<"} == down
        down = {p for p, c in tiles.items() if c == ">"}
        assert len(down) == (1 if depth < 3 else 0)
        reachable = set()
        pending = [next(p for p, c in tiles.items() if c == ("<" if depth else "_"))]
        while pending:
            x, y = pending.pop()
            if (x, y) in reachable or tiles.get((x, y)) not in set("_.+L<>"):
                continue
            reachable.add((x, y))
            pending.extend([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)])
        assert down <= reachable
        for spawn in layout.get("place_monster", []) + layout.get("place_item", []):
            assert (spawn["x"], spawn["y"]) in reachable
    assert "fsc_reserve_pack" in {drop["item"] for drop in floors[-1]["object"]["place_item"]}


def test_expanded_menus_and_box_transactions():
    actions = {
        e["id"]: e["effect"]
        for file in ("shop", "members", "box", "estate", "banking", "vaults")
        for e in json.loads((DATA / f"eoc/{file}.json").read_text())
    }
    for effects in actions.values():
        menu = effects[0]
        if "run_eoc_selector" in menu:
            for field in ("names", "descriptions", "keys"):
                if field in menu:
                    assert len(menu[field]) == len(menu["run_eoc_selector"])
    assert len(actions["EOC_FSC_BLACK"][0]["names"]) == 15
    assert len(actions["EOC_FSC_SHOP_KITS"][0]["names"]) == 16  # Includes Back.
    bulk = actions["EOC_FSC_BOX_BULK"][0]
    assert bulk["if"]["default"] is False
    deposits = actions["EOC_FSC_BOX_IN"][0]["run_eoc_selector"]
    assert len(bulk["then"]) == 3 * len(deposits)
    for index, entry in enumerate(deposits):
        before, scan, after, _ = actions[entry]
        scan = dict(scan, u_map_run_item_eocs="all")
        del scan["title"]
        assert bulk["then"][index * 3 : index * 3 + 3] == [before, scan, after]
    kits = actions["EOC_FSC_BOX_KITS"][0]["run_eoc_selector"]
    assert len(kits) == 15
    for key in kits:
        guard = actions[key][0]
        confirm = guard["then"][0]
        assert confirm["if"]["default"] is False
        changes = confirm["then"]
        fee = sum(x.get("count", 0) for x in changes)
        assert {"math": [f"u_fsc_cents -= {fee}"]} in changes
        for x in changes:
            if "u_spawn_item" in x:
                var = "u_fsc_box_" + x["u_spawn_item"]
                assert {"math": [f"{var} >= {x['count']}"]} in guard["if"]["and"]
                assert {"math": [f"{var} -= {x['count']}"]} in changes
    sales = actions["EOC_FSC_BOX_SELL"][0]["run_eoc_selector"]
    assert len(sales) == 59
    for key in sales:
        _, prompt, offer, guard = actions[key]
        assert "num_input" in prompt["math"][0]
        assert "_qty * " in offer["math"][0]
        var = guard["if"]["and"][-1]["math"][0].split()[-1]
        assert {"math": ["_qty == floor( _qty )"]} in guard["if"]["and"]
        confirm = guard["then"][0]
        assert confirm["if"]["default"] is False
        changes = confirm["then"]
        assert {"math": [f"{var} -= _qty"]} in changes
        assert changes[-1] == {"run_eocs": "EOC_FSC_BOX_RECEIPT"}
    assert actions["EOC_FSC_BOX_RECEIPT"].count({"run_eocs": "EOC_FSC_RECEIPT"}) == 1


def test_vault_connections():
    buildings = json.loads((DATA / "overmap/city_building.json").read_text())
    shops = json.loads((DATA / "overmap/region_overlay.json").read_text())[0]["city"]["shops"]
    for site, top, depth in [
        ("military", 0, 3),
        ("hospital", 0, 2),
        ("factory", 0, 2),
        ("treasury", 2, 5),
    ]:
        key = "fsc_site_" + site
        assert shops[key] > 0
        points = next(x["overmaps"] for x in buildings if x["id"] == key)
        floors = json.loads((DATA / f"mapgen/fsc_vault_{site}.json").read_text())
        down = set()
        for z, point, floor in zip(range(top, -depth - 1, -1), points, floors, strict=True):
            assert point == {"point": [0, 0, z], "overmap": floor["om_terrain"] + "_north"}
            rows = floor["object"]["rows"]
            assert len(rows) == 24 and all(len(row) == 24 for row in rows)
            tiles = {(x, y): c for y, row in enumerate(rows) for x, c in enumerate(row)}
            assert {p for p, c in tiles.items() if c == "<"} == down
            down = {p for p, c in tiles.items() if c == ">"}
            assert len(down) == int(z > -depth)
            for drop in floor["object"].get("place_item", []):
                assert tiles[drop["x"], drop["y"]] == "."
        assert floors[-1]["object"]["place_item"]


def test_estate_and_processing():
    actions = {
        x["id"]: x["effect"]
        for f in ["estate", "box", "banking"]
        for x in json.loads((DATA / f"eoc/{f}.json").read_text())
    }
    gear = json.loads((DATA / "items/series.json").read_text())
    stations = {f["id"]: f for f in json.loads((DATA / "furniture/stations.json").read_text())}
    assert len(stations) == 7
    assert sum(x["id"].startswith("fsc_series_") for x in gear) == 20
    for kit in gear:
        if "use_action" in kit:
            assert kit["use_action"]["furn_type"] in stations
    for station in stations.values():
        (entry,) = station["examine_action"]["effect_on_conditions"]
        assert actions[entry][0] == {"run_eocs": "EOC_FSC_REFRESH_RANK"}
    mill = actions["EOC_FSC_BOX_MILL"][0]["run_eoc_selector"]
    assert len(mill) == 10
    for key in mill:
        fee, guard = actions[key]
        assert "u_fsc_rank >= 5" in fee["math"][0]
        assert "u_fsc_box_limit" in str(guard["if"])
        assert guard["then"][0]["if"]["default"] is False
        assert guard["then"][0]["then"].count({"math": ["u_fsc_cents -= _fee"]}) == 1


def test_processing_preserves_sale_value_limits():
    actions = {x["id"]: x["effect"] for x in json.loads((DATA / "eoc/box.json").read_text())}
    prices = {"u_fsc_box_nail": 0}
    for key in actions["EOC_FSC_BOX_SELL"][0]["run_eoc_selector"]:
        _, _, offer, guard = actions[key]
        var = guard["if"]["and"][-1]["math"][0].split()[-1]
        prices[var] = int(offer["math"][0].split()[-1])
    for key in actions["EOC_FSC_BOX_MILL"][0]["run_eoc_selector"]:
        guard = actions[key][1]
        source, target, *_ = guard["then"][0]["then"]
        src, qty = source["math"][0].split(" -= ")
        dst, count = target["math"][0].split(" += ")
        assert prices[dst] * int(count) <= prices[src] * int(qty) + 100
        assert {"math": [f"{src} >= {qty}"]} in guard["if"]["and"]
        assert {"math": [f"{dst} + {count} <= u_fsc_box_limit"]} in guard["if"]["and"]


def test_bounty_and_policy_guards():
    bank = {x["id"]: x for x in json.loads((DATA / "eoc/banking.json").read_text())}
    for index, victim in enumerate(["zombie", "zombie_brute", "zombie_hulk", "zombie_electric"], 1):
        event = bank[f"EOC_FSC_KILL_{index}"]
        assert event["required_event"] == "character_kills_monster"
        assert event["condition"]["and"] == [
            "u_is_avatar",
            {"math": [f"u_fsc_target == {index}"]},
            {"compare_string": [{"context_val": "victim_type"}, "mon_" + victim]},
        ]
        decrement, reward = event["effect"]
        assert decrement == {"math": ["u_fsc_left -= 1"]}
        assert reward["if"] == {"math": ["u_fsc_left == 0"]}
        assert reward["then"][0] == {"math": ["u_fsc_target = 0"]}
        assert str(reward).count("u_fsc_cents +=") == 1
    complete = bank["EOC_FSC_POLICY_COMPLETE"]["effect"][0]
    for field in ("cover", "visit", "supply"):
        assert {"math": [f"u_fsc_{field} <= time('now')"]} in complete["if"]["and"]
    assert {"math": ["u_fsc_cover = 0"]} in bank["EOC_FSC_CLAIM"]["effect"]
    supply = bank["EOC_FSC_SUPPLY_CLAIM"]["effect"][0]
    assert supply["then"][0]["then"][0] == {"math": ["u_fsc_supply = 0"]}


def test_fiscadris_member_starting_items():
    professions = json.loads((DATA / "professions.json").read_text())
    member = next(p for p in professions if p["id"] == "fsc_member")
    entries = member["items"]["both"]["entries"]
    for item, count in {"fsc_card": 1, "fsc_flyer": 1, "silver_bracelet": 1, "e_scrap": 5}.items():
        matches = [entry for entry in entries if entry.get("item") == item]
        assert len(matches) == 1
        assert matches[0].get("count", 1) == count
        assert matches[0].get("prob", 100) == 100
    (flyer,) = json.loads((DATA / "items/flyer.json").read_text())
    assert flyer["id"] == "fsc_flyer"
    assert "snippet_category" not in flyer
