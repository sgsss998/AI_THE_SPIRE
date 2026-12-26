"""Read original menu objects from validated, independent UI captures."""

import argparse
from collections import Counter
from pathlib import Path
import re

from . import discard_picker, shop_evidence
from .adjudicate import check_original, write_json
from .hand_wire import neow_upgrade_preview
from .map_return_scope import REGULAR_CHESTS, same_room_and_resources


REST_OPTIONS = ("rest", "smith", "recall", "lift", "dig", "toke")
REVIEWED_DIALOGUES = {
    "Big Fish": "exordium.BigFish",
    "Golden Idol": "exordium.GoldenIdolEvent",
    "Living Wall": "exordium.LivingWall",
    "Shining Light": "exordium.ShiningLight",
    "Scrap Ooze": "exordium.ScrapOoze",
    "Liars Game": "exordium.Sssserpent",
    "Purifier": "shrines.PurificationShrine",
    "Lab": "shrines.Lab",
    "FaceTrader": "shrines.FaceTrader",
    "Wheel of Change": "shrines.GremlinWheelGame",
}


def visible_text(text):
    return " ".join(re.sub(r"(?<!\S)#[rgbyp](?=\S)", "", text).split())


def event_choices(game, fields):
    dialogs = [dialog for dialog in fields["dialogs"] if dialog["wait_for_input"] is True]
    if len(dialogs) != 1:
        raise ValueError("Cannot identify one active original dialogue")
    dialogue = dialogs[0]["options"]
    original = [(row["slot"], row["is_disabled"], visible_text(row["msg"])) for row in dialogue]
    bridge = [(row["choice_index"], row["disabled"], visible_text(row["text"]))
              for row in game["screen_state"]["options"]]
    if original != bridge or [slot for slot, _, _ in original] != list(range(len(original))):
        raise ValueError("Independent dialogue and bridge choice slots disagree")
    if any(type(disabled) is not bool for _, disabled, _ in original):
        raise ValueError("Missing original option enabled flag")
    return [{"type": "choose", "slot": slot, "label": label}
            for slot, disabled, label in original if not disabled], ("choose",)


def rest_choices(game, fields):
    if (game["room_type"] != "RestRoom" or game["room_phase"] != "INCOMPLETE"
            or game["screen_state"]["has_rested"] is not False or fields["hidden"] is not False
            or fields["something_selected"] is not False):
        raise ValueError("The original campfire choices are not open")
    options = fields["options"]
    actual = []
    for position, button in enumerate(options):
        label = button["label"].lower()
        expected = "com.megacrit.cardcrawl.ui.campfire." + label.capitalize() + "Option"
        if (button["native_index"] != position or type(button["usable"]) is not bool
                or label not in REST_OPTIONS or button["class"] != expected):
            raise ValueError("Unreviewed original campfire option or physical slot")
        if button["usable"]:
            actual.append(label)
    if len(actual) != len(set(actual)) or actual != game["screen_state"]["rest_options"]:
        raise ValueError("Enabled original campfire options and command order disagree")
    return [{"type": "choose", "slot": slot, "rest_option": label}
            for slot, label in enumerate(actual)], ("choose",)


def completed_rest_evidence(row, capture):
    """Witness the sole exit of a completed campfire from its actual transition."""
    before, after = (row[side]["raw"] for side in ("before", "after"))
    game, moved = before["game_state"], after["game_state"]
    if (row["command"] != "proceed" or row["aid"] != 171
            or game["screen_type"] != "REST" or game["room_type"] != "RestRoom"
            or game["room_phase"] != "COMPLETE" or game["screen_state"]["has_rested"] is not True
            or game["screen_state"]["rest_options"] != []
            or moved["screen_type"] != "MAP" or not same_room_and_resources(game, moved)
            or before["ready_for_command"] is not True or after["ready_for_command"] is not True):
        return None
    ui = capture["public_ui"]
    if (ui["kind"] != "REST" or ui["fields"].get("hidden") is not True or capture["screen_up"]
            or capture.get("room_phase") != "COMPLETE"
            or ui.get("visible_controls_v1", {}).get("campfire_proceed_hidden") is True):
        return None
    actions, domains = [{"type": "proceed"}], ["proceed"]
    available = {"proceed"}
    legal = {171}
    if any(p["id"] != "Potion Slot" for p in capture["potions"]):
        controls = ui.get("visible_controls_v1", {})
        belt = belt_controls(game, capture, controls) if not controls.get("error") else None
        if not belt or any(a["type"] != "potion_discard" for a in belt):
            return None
        actions.extend(belt)
        domains.extend(("potion_use", "potion_discard"))
        available.add("potion")
        legal.update(105 + a["slot"] for a in belt)
    if set(before["available_commands"]) - TRANSPORT != available or set(row["legal"]) != legal:
        return None
    return {"actions": actions, "domains": domains, "gaps": [],
            "complete_screen": "completed_campfire_original_proceed", "observed_settled_exit": True}


def card_choices(game, fields):
    offer = game["screen_state"]
    if game["room_phase"] != "COMBAT" and any(relic["id"] == "Singing Bowl" for relic in game["relics"]):
        raise ValueError("Singing Bowl needs its own original button capture")
    cards = [(row["uuid"], row["id"], row["times_upgraded"]) for row in fields["offered_cards"]]
    bridge = [(row["uuid"], row["id"], row["upgrades"]) for row in offer["cards"]]
    if cards != bridge or not cards or len({card[0] for card in cards}) != len(cards):
        raise ValueError("Independent card offer differs from the bridge rows")
    button = fields["skip_button"]
    required = ("active", "visible", "screen_disabled")
    if any(type(button.get(name)) is not bool for name in required):
        raise ValueError("Original skip button lacks a settled availability flag")
    skip = button["active"] and button["visible"] and not button["screen_disabled"]
    if any(type(flag) is not bool or flag != skip for flag in (fields["skip_available"], offer["skip_available"])):
        raise ValueError("Original skip button and bridge availability disagree")
    result = [{"type": "choose", "slot": slot, "object_uuid": uuid, "object_id": card, "upgrades": level}
              for slot, (uuid, card, level) in enumerate(cards)]
    if skip:
        result.append({"type": "skip"})
    return result, ("choose", "skip")


def map_choices(game, fields):
    view = game["screen_state"]
    if view["boss_available"] or any(relic["id"] == "Wing Boots" for relic in game["relics"]):
        raise ValueError("Special original map controls require a direct witness")
    current = fields["current_node"]
    if (any(current[axis] != view["current_node"][axis] for axis in ("x", "y"))
            or type(fields["dismissable"]) is not bool):
        raise ValueError("Independent map position or dismiss control is unverified")
    nodes = {(node["x"], node["y"]): node for node in fields["nodes"]}
    if len(nodes) != len(fields["nodes"]):
        raise ValueError("Original map has duplicate node coordinates")
    if current["y"] == -1:
        reachable = {xy for xy, node in nodes.items() if xy[1] == 0 and node["edges"]}
    else:
        xy = (current["x"], current["y"])
        edges = nodes[xy]["edges"]
        if any((edge["src_x"], edge["src_y"]) != xy for edge in edges):
            raise ValueError("Original map edges do not belong to the current node")
        reachable = {(edge["dst_x"], edge["dst_y"]) for edge in edges}
    expected = sorted((x, y, nodes[x, y]["symbol"]) for x, y in reachable)
    exposed = [(node["x"], node["y"], node["symbol"]) for node in view["next_nodes"]]
    if expected != exposed:
        raise ValueError("Original map connections and exposed node slots disagree")
    actions = [{"type": "choose", "slot": slot, "x": x, "y": y, "symbol": symbol}
               for slot, (x, y, symbol) in enumerate(expected)]
    if fields["dismissable"]:
        actions.append({"type": "return"})
    return actions, ("choose", "return")


def entered_first_act_boss(row, capture):
    """Bind the sole boss icon when the original actually entered that encounter."""
    before, after = (row[side]["raw"] for side in ("before", "after"))
    game, moved = before["game_state"], after["game_state"]
    ui = capture["public_ui"]
    if (row["command"] != "choose 0" or row["aid"] != 110 or game["screen_type"] != "MAP"
            or game["room_type"] != "RestRoom" or game["room_phase"] != "COMPLETE"
            or game["act"] != 1 or game["floor"] != 15 or not capture["screen_up"]
            or not capture["stable_decision"] or ui["kind"] != "MAP" or ui["status"] != "captured"
            or ui["coverage_gaps"] or before["ready_for_command"] is not True
            or after["ready_for_command"] is not True):
        return None
    view, fields = game["screen_state"], ui["fields"]
    node = view["current_node"]
    if (view["boss_available"] is not True or view["next_nodes"] != [] or node["y"] != 14
            or any(fields["current_node"][axis] != node[axis] for axis in ("x", "y"))
            or fields["dismissable"] is not True or any(r["id"] == "Wing Boots" for r in game["relics"])):
        return None
    expected = {"Hexaghost": "Hexaghost", "The Guardian": "TheGuardian", "Slime Boss": "SlimeBoss"}
    monsters = (moved.get("combat_state") or {}).get("monsters", [])
    if (moved["seed"] != game["seed"] or moved["act"] != 1 or moved["floor"] != 16
            or moved["room_type"] != "MonsterRoomBoss" or moved["room_phase"] != "COMBAT"
            or len(monsters) != 1 or monsters[0]["id"] != expected.get(game["act_boss"])):
        return None
    actions = [{"type": "choose", "slot": 0, "boss_id": monsters[0]["id"]}, {"type": "return"}]
    domains = ("choose", "return")
    available = set(before["available_commands"]) - TRANSPORT
    if not set(domains) <= available:
        return None
    controls = ui.get("visible_controls_v1", {})
    belt = belt_controls(game, capture, controls) if not controls.get("error") else None
    gaps = available - set(domains)
    if belt is not None and bool(belt) == ("potion" in gaps):
        domains += ("potion_use", "potion_discard")
        actions.extend(belt)
        gaps.discard("potion")
    return {"actions": actions, "domains": domains, "gaps": sorted(gaps)}


def claim_choices(game, fields):
    def identity(kind, item, *, original):
        if kind in ("GOLD", "STOLEN_GOLD"):
            if original and item["bonus_gold"] != 0:
                raise ValueError("Bonus gold requires a separate original binding")
            return item["gold"]
        if kind == "SAPPHIRE_KEY":
            return item["linked_relic_id"] if original else item["link"]["id"]
        if kind == "CARD":
            return None
        if kind in ("RELIC", "POTION"):
            return item[kind.lower()]["id"]
        raise ValueError(f"Unreviewed original reward item type {kind}")

    items = fields["rewards"]
    if any(item["native_index"] != slot or item["is_done"] is not False or item["ignore_reward"] is not False
           for slot, item in enumerate(items)):
        raise ValueError("Original reward slots include a completed or disabled item")
    original = [(item["type"], identity(item["type"], item, original=True)) for item in items]
    visible = game["screen_state"]["rewards"]
    exposed = [(item["reward_type"], identity(item["reward_type"], item, original=False)) for item in visible]
    if original != exposed:
        raise ValueError("Original reward objects and exposed choices disagree")
    if any(kind == "POTION" for kind, _ in original) and (
            not any(row["id"] == "Potion Slot" for row in game["potions"])
            or any(row["id"] == "Sozu" for row in game["relics"])):
        raise ValueError("This potion claim needs a direct original capacity witness")
    return [{"type": "choose", "slot": slot, "reward_type": kind, "object": obj}
            for slot, (kind, obj) in enumerate(original)], ("choose",)


def unopened_chest_controls(game, fields):
    chest = game["screen_state"]
    native = fields["chest"]
    chest_type = chest["chest_type"]
    if (game["room_type"] != "TreasureRoom" or game["room_phase"] != "COMPLETE"
            or chest_type not in REGULAR_CHESTS or chest["chest_open"] is not False
            or native["class"] != "com.megacrit.cardcrawl.rewards.chests." + chest_type
            or native["is_open"] is not False or game["choice_list"] != ["open"]):
        raise ValueError("The original unopened chest does not match the observed treasure room")
    return [{"type": "choose", "slot": 0}, {"type": "proceed"}], ("choose", "proceed")


READERS = {"EVENT": event_choices, "CARD_REWARD": card_choices, "REST": rest_choices,
           "MAP": map_choices, "COMBAT_REWARD": claim_choices, "CHEST": unopened_chest_controls}
TRANSPORT = {"key", "click", "wait", "state"}
DECISION_DOMAINS = {"play", "potion_use", "potion_discard", "choose", "unchoose", "end",
                    "proceed", "confirm", "cancel", "return", "skip", "leave"}


def ordinary_prize_can_be_reopened(previous, current, evidence):
    """A map return is substantive when a witnessed prize remains claimable."""
    if previous is None or previous["command"] != "proceed":
        return False
    if previous["after"]["raw_hash"] != current["before"]["raw_hash"]:
        return False
    if not evidence or not any(action["type"] == "return" for action in evidence["actions"]):
        return False
    prize = previous["before"]["raw"]["game_state"]
    view = current["before"]["raw"]["game_state"]
    held = [p["id"] for p in prize["potions"] if p["id"] != "Potion Slot"]
    if (prize["screen_type"] != "COMBAT_REWARD" or view["screen_type"] != "MAP"
            or prize["room_type"] != "MonsterRoom" or prize["room_phase"] != "COMPLETE"
            or not all(prize[name] == view[name] for name in ("seed", "act", "floor", "room_type"))
            or prize["act"] != 1 or held not in ([], ["Energy Potion"], ["Swift Potion"])
            or (held and prize["potions"][0]["id"] != held[0])):
        return False
    kinds = [item["reward_type"] for item in prize["screen_state"]["rewards"]]
    if "POTION" in kinds and len(held) == len(prize["potions"]):
        return False
    return bool(kinds) and set(kinds) <= {"GOLD", "CARD", "POTION"} and len(kinds) == len(set(kinds))


def reward_controls_complete(game, capture, actions, domains, gaps):
    """Close the reward actions only after all live controls are matched."""
    if gaps or not discard_only_belt_complete(capture, actions, domains):
        return None
    if game["screen_type"] == "COMBAT_REWARD" and {"choose", "proceed"} <= set(domains):
        from .reward_menu_scope import combat_reward_scope

        claims = [item for item in actions if item["type"] == "choose"]
        if any(action["type"] == "proceed" for action in actions):
            return combat_reward_scope(game, capture, claims)
    if (game["screen_type"] == "CARD_REWARD" and {"choose", "skip"} <= set(domains)
            and game["act"] == 1 and game["room_phase"] == "COMPLETE" and capture["screen_up"]
            and game["room_type"] in {"MonsterRoom", "MonsterRoomBoss"}
            and capture["room_class"] == "com.megacrit.cardcrawl.rooms." + game["room_type"]
            and not any(relic["id"] in {"Singing Bowl", "Prayer Wheel", "Question Card", "Busted Crown"}
                        for relic in game["relics"])
            and sum(action["type"] == "choose" for action in actions) == 3
            and any(action["type"] == "skip" for action in actions)):
        return "ordinary_first_act_three_card_reward"
    return None


def discard_only_belt_complete(capture, actions, domains):
    held = [(potion["slot"], potion["id"]) for potion in capture["potions"] if potion["id"] != "Potion Slot"]
    if not held:
        return True
    discards = [(action["slot"], action["object_id"]) for action in actions if action["type"] == "potion_discard"]
    return ({"potion_use", "potion_discard"} <= set(domains) and discards == held
            and not any(action["type"] == "potion_use" for action in actions))


def belt_controls(game, capture, controls, *, picker_targets=None):
    """Match independently read base potion guards to the exact exposed belt slots."""
    actual = [potion for potion in capture["potions"] if potion["id"] != "Potion Slot"]
    belt = controls.get("belt")
    if not actual or type(belt) is not list or len(belt) != len(actual):
        return None
    exposed = game["potions"]
    matched = []
    for native, guard in zip(actual, belt, strict=True):
        slot = native["slot"]
        if type(slot) is not int or not 0 <= slot < len(exposed):
            return None
        bridged = exposed[slot]
        if ((guard.get("slot"), guard.get("id"), guard.get("obtained")) != (slot, native["id"], True)
                or guard["id"] != bridged["id"] or guard.get("target_required") != native["target_required"]):
            return None
        use, discard = guard.get("base_can_use"), guard.get("base_can_discard")
        if type(use) is not bool or type(discard) is not bool:
            return None
        if (use, discard) != (bridged.get("can_use"), bridged.get("can_discard")):
            return None
        if discard:
            matched.append({"type": "potion_discard", "slot": slot, "object_id": native["id"]})
        if use:
            targets = [None]
            if guard["target_required"] and guard["id"] == "FearPotion" and picker_targets is not None:
                # The original accepts either living target before or after a
                # card is selected, then applies the potion on confirmation.
                targets = picker_targets
                if guard.get("target_slots", targets) != targets:
                    return None
            elif guard["target_required"]:
                enemies = (game.get("combat_state") or {}).get("monsters", [])
                physical = capture.get("monsters") or []
                if len(enemies) != len(physical) or not capture["stable_combat"]:
                    return None
                targets = []
                for index, (enemy, witness) in enumerate(zip(enemies, physical, strict=True)):
                    gone = any(witness[k] for k in ("is_dead", "is_dying", "escaped", "is_escaping", "half_dead"))
                    if ((enemy["id"], enemy["current_hp"], enemy["max_hp"]) !=
                            (witness["id"], witness["hp"], witness["max_hp"])):
                        return None
                    if not gone and not enemy["is_gone"] and not enemy["half_dead"] and enemy["current_hp"] > 0:
                        targets.append(index)
                if not targets or targets != guard.get("target_slots"):
                    return None
            matched.extend({"type": "potion_use", "slot": slot, "object_id": native["id"], "target": target}
                           for target in targets)
    return matched


def discard_picker_belt(raw, capture):
    if (discard_picker.selection(raw, capture) is None
            or "potion" not in raw["available_commands"]):
        return None
    controls = capture["public_ui"].get("visible_controls_v1", {})
    if controls.get("error"):
        return None
    game = raw["game_state"]
    if any(p["requires_target"] != native["target_required"]
           for p, native in zip(game["potions"], capture["potions"], strict=True) if p["id"] != "Potion Slot"):
        return None
    targets = discard_picker.live_targets(game, capture)
    return belt_controls(game, capture, controls, picker_targets=targets)


def combat_controls(raw, capture, controls):
    game = raw["game_state"]
    if raw["ready_for_command"] is not True or capture["stable_combat"] is not True or controls.get("error"):
        return {"actions": [], "domains": [], "gaps": ["unsettled_original_combat"]}
    reviewed = controls["card_eligibility"]
    original = capture["hand"]
    bridge = game["combat_state"]["hand"]
    if len(reviewed) != len(original) or len(original) != len(bridge):
        return {"actions": [], "domains": [], "gaps": ["unreviewed_card_guard"]}
    actions = []
    for slot, (seen, card, exposed) in enumerate(zip(reviewed, original, bridge, strict=True)):
        targets = seen["playable_targets"]
        if (seen["slot"] != slot or any(seen[key] != card[key] or seen[key] != exposed[key] for key in ("uuid", "id"))
                or type(exposed["is_playable"]) is not bool or bool(targets) != exposed["is_playable"]):
            return {"actions": [], "domains": [], "gaps": ["combat_guard_disagrees_with_original_frame"]}
        actions.extend({"type": "play", "slot": slot, "target": target, "object_id": seen["id"],
                        "object_uuid": seen["uuid"]} for target in targets)
    domains = ("play",)
    original_menu = capture["independent_legal_actions"]
    button = controls.get("end_turn", {})
    end_flags = ("enabled", "cached_disabled", "dragging_card", "targeting_card")
    if (original_menu["boundary"]["admissible"]
            and all(type(button.get(flag)) is bool for flag in end_flags)):
        # The original update recomputes the cached disabled bit from the
        # current screen, drag and target mode before handling an end input.
        domains += ("end",)
        if button["enabled"] and not (button["dragging_card"] or button["targeting_card"]):
            actions.append({"type": "end"})
    elif (original_menu["boundary"]["admissible"] and "end" in original_menu["known_domains"]
          and "end" not in original_menu["unknown_domains"]):
        domains += ("end",)
        actions.extend({"type": "end"} for item in original_menu["semantic_actions"] if item["type"] == "end")
    return {"actions": actions, "domains": domains, "gaps": []}


def extract(raw, capture):
    """Keep independently proved action domains and gaps in the same record."""
    game = raw["game_state"]
    screen = game["screen_type"]
    reader = READERS.get(screen)
    ui = capture["public_ui"]
    controls = ui.get("visible_controls_v1", {})
    merchant_stock = None
    if screen == "HAND_SELECT":
        potions = discard_picker_belt(raw, capture)
        actions = potions or []
        domains = ("potion_use", "potion_discard") if potions is not None else ()
        unchoose = discard_picker.selected_click(raw, capture)
        if unchoose:
            actions.append(unchoose)
            domains += ("unchoose",)
        return {"actions": actions, "domains": domains, "gaps": []} if domains else None
    if (screen == "GRID" and neow_upgrade_preview(raw)
            and ui["kind"] == screen and ui["decision_boundary"] is True
            and capture["stable_decision"] and controls.get("upgrade_preview_cancel_hidden") is False):
        return {"actions": [{"type": "cancel"}], "domains": ["cancel"], "gaps": []}
    if screen == "NONE" and "card_eligibility" in controls:
        result = combat_controls(raw, capture, controls)
        actions, domains, source_gaps = result["actions"], result["domains"], result["gaps"]
    elif screen in ("SHOP_ROOM", "SHOP_SCREEN"):
        try:
            result = shop_evidence.original_shop_evidence(raw, capture)
        except (KeyError, TypeError, ValueError) as error:
            return {"actions": [], "domains": [], "gaps": [str(error)]}
        if result is None:
            return {"actions": [], "domains": [], "gaps": ["unsettled_original_merchant"]}
        actions, domains, source_gaps = result["actions"], result["domains"], result["gaps"]
        merchant_stock = result.get("shop_stock")
    elif reader is None:
        return None
    else:
        if (raw["ready_for_command"] is not True or capture["stable_decision"] is not True
                or ui["decision_boundary"] is not True or ui["status"] != "captured"
                or ui["kind"] != screen or ui["coverage_gaps"]):
            return {"actions": [], "domains": [], "gaps": ["unsettled_or_incomplete_original_ui"]}
        try:
            actions, domains = reader(game, ui["fields"])
        except (KeyError, TypeError, ValueError) as error:
            return {"actions": [], "domains": [], "gaps": [str(error)]}
        if screen == "CARD_REWARD" and game["room_phase"] == "COMBAT":
            rule = capture["independent_legal_actions"]
            actual = {(item["type"], item.get("choice_index"), item.get("object_uuid"))
                      for item in rule["semantic_actions"] if item["type"] in domains}
            expected = {(item["type"], item.get("slot"), item.get("object_uuid")) for item in actions}
            if rule["status"] != "complete" or rule["unknown_domains"] or actual != expected:
                return {"actions": [], "domains": [], "gaps": ["combat_offer_menu_independent_rule_incomplete"]}
        source_gaps = []
    available = set(raw["available_commands"]) - TRANSPORT
    observed = {action["type"] for action in actions}
    disputed = available.intersection(domains) ^ observed
    if disputed:
        if screen != "NONE":
            return {"actions": [], "domains": [], "gaps": ["original_menu_disagrees_with_transport"]}
        # One conflicting control does not invalidate the independently
        # witnessed cards, targets, or other actions in the same frame.
        actions = [action for action in actions if action["type"] not in disputed]
        domains = tuple(domain for domain in domains if domain not in disputed)
    gaps = sorted(set(source_gaps) | (available - set(domains)))
    if any(potion["id"] != "Potion Slot" for potion in capture["potions"]) and "potion" not in gaps:
        gaps.append("potion")
    if not controls.get("error") and not source_gaps:
        if screen == "COMBAT_REWARD" and type(controls.get("reward_proceed_hidden")) is bool:
            shown = not controls["reward_proceed_hidden"]
            if shown == ("proceed" in available):
                domains += ("proceed",)
                if shown:
                    actions.append({"type": "proceed"})
                    gaps.remove("proceed")
        belt = belt_controls(game, capture, controls)
        if belt is not None and bool(belt) == ("potion" in available):
            domains += ("potion_use", "potion_discard")
            actions.extend(belt)
            gaps.remove("potion")
    result = {"actions": actions, "domains": domains, "gaps": gaps}
    if merchant_stock is not None:
        result["shop_stock"] = merchant_stock
    if disputed:
        result["disputed_domains"] = sorted(disputed)
    if screen in ("COMBAT_REWARD", "CARD_REWARD"):
        complete = reward_controls_complete(game, capture, actions, domains, gaps)
        if complete:
            result["complete_screen"] = complete
        elif (screen == "CARD_REWARD" and game["floor"] == 0
              and game["room_type"] == "NeowRoom" and game["room_phase"] == "EVENT"
              and capture["room_class"] == "com.megacrit.cardcrawl.neow.NeowRoom" and capture["screen_up"]
              and not gaps and available == {"choose", "skip"}
              and sum(a["type"] == "choose" for a in actions) == 3
              and all(p["id"] == "Potion Slot" for p in capture["potions"])):
            result["complete_screen"] = "neow_original_three_card_offer"
    elif (screen in ("SHOP_ROOM", "SHOP_SCREEN") and not gaps
          and discard_only_belt_complete(capture, actions, domains)):
        result["complete_screen"] = "verified_merchant_" + screen.lower()
    elif (screen == "CHEST" and capture["room_class"] == "com.megacrit.cardcrawl.rooms.TreasureRoom"
          and not capture["screen_up"] and not gaps and {"choose", "proceed"} <= set(domains)
          and discard_only_belt_complete(capture, actions, domains)):
        result["complete_screen"] = "regular_chest_open_or_proceed"
    elif (screen == "REST" and not gaps and not capture["screen_up"] and "choose" in domains
          and discard_only_belt_complete(capture, actions, domains)):
        result["complete_screen"] = "open_campfire_verified_belt"
    elif (screen == "EVENT" and game["room_type"] == "EventRoom" and game["room_phase"] == "EVENT"
          and not gaps and not capture["screen_up"] and "choose" in domains
          and discard_only_belt_complete(capture, actions, domains)
          and ui["fields"].get("event_class") ==
              "com.megacrit.cardcrawl.events." + REVIEWED_DIALOGUES.get(game["screen_state"]["event_id"], "")):
        result["complete_screen"] = "reviewed_event_dialogue_verified_belt"
    elif (screen == "EVENT" and game["floor"] == 0 and game["room_phase"] == "EVENT"
            and ui.get("fields", {}).get("event_class") == "com.megacrit.cardcrawl.neow.NeowEvent"
            and not capture["screen_up"] and available == {"choose"} and not gaps
            and all(potion["id"] == "Potion Slot" for potion in capture["potions"])):
        result["complete_screen"] = "neow_dialogue_empty_belt"
    elif (screen == "MAP" and game["floor"] == 0 and game["room_type"] == "NeowRoom"
          and game["room_phase"] == "COMPLETE" and capture["screen_up"] and not gaps
          and available == {"choose", "return"}
          and game["screen_state"]["current_node"]["y"] == -1
          and all(potion["id"] == "Potion Slot" for potion in capture["potions"])):
        # An original return opens the same sole Leave prompt. Reopening the
        # map reproduces all nodes and leaves the same deck and resources.
        result["complete_screen"] = "opening_map_empty_belt"
    elif (screen == "MAP" and game["act"] == 2 and game["floor"] == 17 and game["room_type"] == "EmptyRoom"
          and game["room_phase"] == "COMPLETE" and capture["screen_up"] and not gaps
          and "choose" in available and "return" not in available
          and game["screen_state"]["current_node"]["y"] == -1 and ui["fields"]["dismissable"] is False
          and discard_only_belt_complete(capture, actions, domains)):
        result["complete_screen"] = "second_act_opening_map"
    return result


def compare_candidate(evidence, row, frame, engine, bind_action):
    """Compare only the named domains with the current candidate's public mask."""
    if not evidence["domains"]:
        return {"original": evidence, "status": "unverified"}
    from silent_env.action193 import CHOICE_COUNT, choice_action
    from ..double_split.coordinates import encode

    choice_ids = {choice_action(i) for i in range(CHOICE_COUNT)}
    controls = {"skip": 177, "return": 176, "proceed": 171, "end": 170, "cancel": 173, "leave": 178}
    potion_offset = {"potion_use": 70, "potion_discard": 105}
    domain_ids = {"choose": choice_ids, "play": set(range(60)) | set(range(193, 213)),
                  "unchoose": set(range(179, 189)),
                  "potion_use": set(range(70, 100)) | set(range(213, 223)), "potion_discard": set(range(105, 110)),
                  **{kind: {aid} for kind, aid in controls.items()}}
    covered = set.union(*(domain_ids[domain] for domain in evidence["domains"]))
    candidate = {aid for aid in covered if aid < len(frame.supported_actions) and frame.supported_actions[aid]}
    expected = set()
    unbound = []
    shown = None
    if "shop_stock" in evidence:
        shown = shop_evidence.model_shelf(frame, engine)
        if not shop_evidence.check_stock(evidence["shop_stock"], shown, engine):
            unbound.append({"reason": "Model shelf does not preserve the original objects, prices and slots"})
    for item in evidence["actions"]:
        kind = item["type"]
        if kind == "choose":
            slot = item["slot"]
            if "merchandise" in item:
                aid = shop_evidence.bind_merchandise(item["merchandise"], engine, shown)
                binding = {"merchant_item": item["merchandise"]}
            else:
                aid, binding = bind_action(dict(row, aid=choice_action(slot), command=f"choose {slot}"), frame, engine)
            if (aid in choice_ids and evidence.get("complete_screen") == "reviewed_event_dialogue_verified_belt"
                    and frame.state.vector[6] == 1):
                offset = 322 + 6 * (aid - 110)
                candidate_option = frame.state.vector[offset:offset + 6]
                if candidate_option[:2] != (8, slot) or not candidate_option[5]:
                    unbound.append({"original_action": item, "binding": binding,
                                    "candidate_option": candidate_option})
                    continue
        elif kind == "unchoose":
            aid, binding = bind_action(dict(row, aid=179 + item["slot"], command="click"), frame, engine)
        elif kind == "play":
            slot, target = item["slot"], item["target"]
            if target is None:
                command, original_aid = f"play {slot+1}", slot
            else:
                command, original_aid = f"play {slot+1} {target}", encode("play", slot, target)
            aid, binding = bind_action(dict(row, aid=original_aid, command=command), frame, engine)
        elif kind in potion_offset:
            slot = item["slot"]
            command = "use" if kind == "potion_use" else "discard"
            target = item.get("target")
            cmd = f"potion {command} {slot}"
            native_aid = potion_offset[kind] + slot
            if target is not None:
                cmd += f" {target}"
                native_aid = encode("potion", slot, target)
            aid, binding = bind_action(dict(row, aid=native_aid, command=cmd), frame, engine)
        else:
            aid, binding = bind_action(dict(row, aid=controls[kind], command=kind), frame, engine)
        if aid is None or aid not in domain_ids[kind] or aid in expected:
            unbound.append({"original_action": item, "binding": binding})
        else:
            expected.add(aid)
    return {"original": evidence, "candidate_actions": sorted(candidate),
            "missing": sorted(expected - candidate), "extra": sorted(candidate - expected), "unbound": unbound,
            "full_candidate_mask": frame.policy_mask == frame.supported_actions}


def coverage(journal, captures, replay_rows, acknowledgements):
    """Require original action evidence even when an input trace replays end to end."""
    verified = 0
    gaps = []
    replay = {row["index"]: row for row in replay_rows}
    for row in journal:
        index = row["index"]
        snapshot = row["before"]
        source = captures[snapshot["session"], snapshot["sequence"]]["independent_legal_actions"]
        review = replay.get(index, {}).get("action_review")
        if review is None:
            gaps.append({"index": index, "reason": "original_decision_not_replayed"})
            continue

        witness = review.get("independent_visible_menu", {})
        independent = witness.get("original", {})
        independent_domains = (DECISION_DOMAINS if independent.get("complete_screen")
                               else set(independent.get("domains", ())))
        upstream_domains = set(source["known_domains"]) - set(source["unknown_domains"])
        unresolved = sorted((DECISION_DOMAINS - independent_domains - upstream_domains)
                            | set(independent.get("disputed_domains", ())))
        missing = set(witness.get("missing", ()))
        if review.get("map_return_only_control"):
            missing.discard(176)
        discrepancy = bool(missing or witness.get("extra") or witness.get("unbound") or any(
            review[key] for key in ("missing", "unbound", "unmatched_model_actions")))
        if index in acknowledgements:
            discrepancy = False
        original_settled = source["boundary"]["admissible"] is True or independent.get("observed_settled_exit") is True
        model_complete = review["declared_complete"] is True and witness.get("full_candidate_mask") is not False
        if original_settled and model_complete and not unresolved and not discrepancy:
            verified += 1
        else:
            gaps.append({"index": index, "unproved_domains": unresolved, "original_settled": original_settled,
                         "candidate_mask_complete": model_complete, "discrepancy": discrepancy})
    return {"original_decisions": len(journal), "verified_decisions": verified, "gaps": gaps,
            "complete": bool(journal) and not gaps}


def audit(folder, historical):
    from experiments.sa_calibration_round3.fresh import replay as view

    journal, _, meta = check_original(folder, dev=historical)
    if any(row["before"]["sequence"] >= row["after"]["sequence"] for row in journal) or any(
            left["after"] != right["before"] for left, right in zip(journal, journal[1:])):
        raise ValueError("Original decisions are not one continuous sequence of settled frames")
    checked = []
    for step in journal:
        before = step["before"]
        raw = before["raw"]
        capture = view.NATIVE[before["session"], before["sequence"]]
        result = extract(raw, capture)
        if result is None:
            continue
        game = raw["game_state"]
        checked.append({"index": step["index"], "floor": game["floor"], "screen": game["screen_type"],
                        "raw_sha256": before["raw_hash"], **result})
    return {"archive": meta, "original_decisions": len(journal), "reviewed_menu_decisions": len(checked),
            "bound_decisions": sum(bool(row["domains"]) for row in checked),
            "unresolved": dict(Counter(gap for row in checked for gap in row["gaps"])), "decisions": checked}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--historical", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = audit(args.archive, args.historical)
    write_json(args.output, report)
    print(report["reviewed_menu_decisions"], report["bound_decisions"], report["unresolved"])


if __name__ == "__main__":
    main()
