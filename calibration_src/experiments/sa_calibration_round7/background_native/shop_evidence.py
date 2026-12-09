"""Independently bind original merchant offers to the current policy shelf."""

from collections import Counter


KINDS = {"cards": 1, "relics": 2, "potions": 3, "purge": 11}


def label(text):
    return "".join(c.lower() for c in text if c.isalnum())


def shelf(game, fields):
    """Validate the command order against actual objects and the wallet."""
    bridge = game["screen_state"]
    if type(fields["purge_available"]) is not bool or fields["purge_available"] != bridge["purge_available"]:
        raise ValueError("Original card-removal service status disagrees")
    offers = []
    if fields["purge_available"]:
        price = fields["actual_purge_cost"]
        if price != fields["purge_cost"] or price != bridge["purge_cost"]:
            raise ValueError("Original card-removal price differs")
        offers.append(dict(kind="purge", id="purge", name="purge", price=price, upgrades=0, store_slot=13))

    cards = []
    for group in ("colored_cards", "colorless_cards"):
        for slot, row in enumerate(fields[group]):
            if row["native_index"] != slot:
                raise ValueError("Original card shelf has an ambiguous physical occurrence")
            actual = row["card"]
            cards.append((actual["uuid"], actual["id"], actual["times_upgraded"], row["price"]))
    exposed = [(card["uuid"], card["id"], card["upgrades"], card["price"]) for card in bridge["cards"]]
    if cards != exposed:
        raise ValueError("Original physical card shelf differs from the displayed list")
    for index, card in enumerate(bridge["cards"]):
        offers.append(dict(kind="cards", id=card["id"], name=card["name"], price=card["price"],
                           upgrades=card["upgrades"], instance=card["uuid"], original_position=index))

    for kind, name, offset in (("relics", "relic", 7), ("potions", "potion", 10)):
        displayed = []
        occupied = set()
        for row in fields[kind]:
            slot, sold = row["slot"], row["is_purchased"]
            if type(slot) is not int or slot not in range(3) or slot in occupied or type(sold) is not bool:
                raise ValueError("Original merchant slot or sale flag is invalid")
            occupied.add(slot)
            if not sold:
                displayed.append((row[name]["id"], row["price"], slot))
        if [(i, p) for i, p, _ in displayed] != [(item["id"], item["price"]) for item in bridge[kind]]:
            raise ValueError("Original physical merchandise differs from the displayed list")
        for (identity, price, slot), item in zip(displayed, bridge[kind], strict=True):
            offers.append(dict(kind=kind, id=identity, name=item["name"], price=price,
                               upgrades=0, store_slot=offset + slot))
    if any(type(item["price"]) is not int or item["price"] < 0 for item in offers):
        raise ValueError("Original merchant has an invalid price")

    available = [item for item in offers if item["price"] <= game["gold"]]
    if [label(item["name"]) for item in available] != [label(x) for x in game.get("choice_list") or []]:
        raise ValueError("Original affordable merchant order differs from the commands")
    no_slot = not any(p["id"] == "Potion Slot" for p in game["potions"])
    actions = [dict(type="choose", slot=i, merchandise=item,
                    full_belt_rejection=no_slot and item["kind"] == "potions")
               for i, item in enumerate(available)]
    return actions, offers


def original_shop_evidence(raw, capture):
    game = raw["game_state"]
    screen = game["screen_type"]
    ui = capture["public_ui"]
    visible = ui.get("visible_controls_v1", {})
    if (screen not in ("SHOP_SCREEN", "SHOP_ROOM") or game["room_type"] != "ShopRoom"
            or game["room_phase"] != "COMPLETE" or raw["ready_for_command"] is not True
            or capture["stable_decision"] is not True or ui["decision_boundary"] is not True
            or ui["status"] != "captured" or ui["coverage_gaps"]):
        return None
    if screen == "SHOP_ROOM":
        hidden = visible.get("shop_proceed_hidden") is True
        available = raw["available_commands"]
        if (ui["kind"] != "SHOP_ROOM" or capture["screen_up"] or ui["fields"]["merchant_room"] is not True
                or game.get("choice_list") != ["shop"]
                or (hidden and ("key" not in available or "proceed" not in available))):
            return None
        # At a settled shop door the original map shortcut opens the same
        # map even while its proceed arrow is still hidden.
        control = "map_shortcut" if hidden else "proceed"
        actions = [{"type": "choose", "slot": 0, "merchant": True}, {"type": "proceed", "control": control}]
        return {"actions": actions, "domains": ("choose", "proceed"), "gaps": []}
    if ui["kind"] != "SHOP" or not capture["screen_up"] or visible.get("shop_leave_hidden") is True:
        return None
    actions, offers = shelf(game, ui["fields"])
    actions.append({"type": "leave"})
    return {"actions": actions, "domains": ("choose", "leave"), "gaps": [], "shop_stock": offers}


def _matches(row, item, engine):
    v = row
    kind = KINDS[item["kind"]]
    if v[0] != kind or v[3] != item["price"] or v[2] != item["upgrades"]:
        return False
    if kind == 11:
        return True
    source = engine._source._backend
    names = {1: source.CARD_IDS, 2: source.RELIC_NAMES, 3: source.POTION_NAMES}[kind]
    return 1 <= v[1] <= len(names) and label(names[int(v[1]) - 1]) in (label(item["id"]), label(item["name"]))


def model_shelf(frame, engine):
    from ..late_shops import session as rules

    source = engine._source._current
    if (frame.page != "SHOP_SCREEN" or source is None or source.engine_steps != frame.engine_steps
            or source.raw_base[2] != frame.state.vector[2] or source.raw_base[6] != 8
            or source.packet_sha256 != source.choice_metadata.get("packet_sha256")):
        return None
    try:
        physical = rules.shop_rows(source.raw_base)
    except ValueError:
        return None
    state = frame.state.vector
    shown = [(row[0], state[i:i + 6]) for row, i in zip(physical, range(322, 706, 6))]
    populated = [state[i:i + 6] for i in range(322, 706, 6) if state[i]]
    if len(shown) != len(populated) or [r for _, r in shown] != populated:
        return None
    if any(pub[:4] != inner[:4] for (_, pub), (_, inner) in zip(shown, physical, strict=True)):
        return None
    return shown


def bind_merchandise(item, engine, shown):
    if shown is None:
        return None
    choices = []
    source = engine._source._current
    for index, (slot, row) in enumerate(shown):
        action = 110 + index
        if not _matches(row, item, engine):
            continue
        if "store_slot" in item and item["store_slot"] != slot:
            continue
        description = source.choice_metadata["choices"][slot]
        if (description["slot"] == slot and description["described"]
                and description["source_ref"]["container"] == "displayed_shop_slots"
                and description["sim_action"] == 81 + slot):
            choices.append(action)
    return choices[0] if len(choices) == 1 else None


def check_stock(offers, shown, engine):
    if shown is None:
        return False
    expected = Counter(KINDS[item["kind"]] for item in offers)
    if expected != Counter(r[0] for _, r in shown):
        return False
    remaining = shown.copy()
    for item in offers:
        matching = [i for i, (slot, row) in enumerate(remaining) if _matches(row, item, engine)
                    and ("store_slot" not in item or slot == item["store_slot"])]
        if not matching:
            return False
        remaining.pop(matching[0])
    return not remaining
