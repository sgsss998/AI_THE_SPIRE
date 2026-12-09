"""Classify original map returns by the still-available actions in the source room."""

REGULAR_CHESTS = {"SmallChest", "MediumChest", "LargeChest"}


def same_room_and_resources(left, right):
    keys = ("seed", "act", "floor", "room_type", "current_hp", "max_hp", "gold", "relics", "potions")
    if any(left[key] != right[key] for key in keys):
        return False
    fields = ("uuid", "id", "upgrades")
    first, second = ([tuple(card[field] for field in fields) for card in game["deck"]]
                     for game in (left, right))
    return first == second


def room_under_map(previous, current):
    if previous is None or previous["after"]["raw_hash"] != current["before"]["raw_hash"]:
        return None
    prior = previous["before"]["raw"]
    current_raw = current["before"]["raw"]
    if (current_raw["game_state"]["screen_type"] != "MAP" or "return" not in current_raw["available_commands"]
            or not same_room_and_resources(prior["game_state"], current_raw["game_state"])):
        return None
    return prior


def presentation_only(previous, current, *, discard_control_matched=False, empty_reward_observed=False):
    prior = room_under_map(previous, current)
    if prior is None:
        return None
    game = prior["game_state"]
    held = any(p["id"] != "Potion Slot" for p in game["potions"])
    controls = set(prior["available_commands"]) - {"key", "click", "wait", "state"}
    room = game["room_type"]
    empty_rewards = room == "MonsterRoom" or (room in {"TreasureRoom", "EventRoom"} and empty_reward_observed)
    if (empty_rewards and game["room_phase"] == "COMPLETE"
            and game["screen_type"] == "COMBAT_REWARD" and previous["command"] == "proceed"
            and game["screen_state"]["rewards"] == []
            and (controls == {"proceed"} and not held
                 or controls == {"proceed", "potion"} and held and discard_control_matched)):
        return "map_return_to_empty_combat_reward"
    if (room == "RestRoom" and game["room_phase"] == "COMPLETE"
            and game["screen_type"] == "REST" and previous["command"] == "proceed"
            and game["screen_state"]["has_rested"] is True and not game["screen_state"]["rest_options"]
            and (controls == {"proceed"} and not held
                 or controls == {"proceed", "potion"} and held and discard_control_matched)):
        return "map_return_to_completed_campfire"
    event = game["screen_state"].get("event_id")
    controls_match = controls == {"choose"} and not held or (
        event in {"Golden Idol", "Purifier"} and controls == {"choose", "potion"}
        and held and discard_control_matched
    )
    if (room == "EventRoom" and game["screen_type"] == "EVENT"
            and event in ("Golden Idol", "Scrap Ooze", "Purifier", "Wheel of Change")
            and game["choice_list"] == ["leave"]
            and len(game["screen_state"]["options"]) == 1
            and game["screen_state"]["options"][0]["disabled"] is False
            and previous["command"] == "choose 0" and controls_match):
        return "map_return_to_completed_event"
    return None


def shop_return_scope(previous, current, earlier_shop, *, discard_control_matched=False):
    prior = room_under_map(previous, current)
    if prior is None or earlier_shop is None or previous["command"] != "proceed":
        return None
    game, shop = prior["game_state"], earlier_shop["game_state"]
    if (game["screen_type"] != "SHOP_ROOM" or game["room_type"] != "ShopRoom"
            or game.get("choice_list") != ["shop"] or "choose" not in prior["available_commands"]
            or shop["screen_type"] != "SHOP_SCREEN" or not same_room_and_resources(game, shop)):
        return None
    controls = set(earlier_shop["available_commands"]) - {"key", "click", "wait", "state"}
    if "choose" in controls and shop.get("choice_list"):
        return "shop_with_remaining_choices"
    held = any(p["id"] != "Potion Slot" for p in shop["potions"])
    if not shop.get("choice_list") and (
            controls == {"leave"} and not held
            or controls == {"leave", "potion"} and held and discard_control_matched):
        return "map_return_to_unaffordable_shop"
    return None


def unopened_chest_return(previous, current):
    prior = room_under_map(previous, current)
    if prior is None or previous["command"] != "proceed":
        return False
    game = prior["game_state"]
    return (game["room_type"] == "TreasureRoom" and game["screen_type"] == "CHEST"
            and game["room_phase"] == "COMPLETE" and game["screen_state"]["chest_type"] in REGULAR_CHESTS
            and game["screen_state"]["chest_open"] is False and game["choice_list"] == ["open"]
            and "choose" in prior["available_commands"])
