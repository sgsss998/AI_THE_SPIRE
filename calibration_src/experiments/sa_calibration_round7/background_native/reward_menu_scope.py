"""Identify settled reward menus whose remaining controls were witnessed."""

def combat_reward_scope(game, capture, claims):
    if game["act"] != 1 or game["room_phase"] != "COMPLETE" or not capture["screen_up"]:
        return None
    room = game["room_type"]
    if capture["room_class"] != "com.megacrit.cardcrawl.rooms." + room:
        return None
    kinds = [action["reward_type"] for action in claims]
    identities = [(action["reward_type"], action["object"]) for action in claims]
    if len(identities) != len(set(identities)):
        return None
    if room == "MonsterRoom":
        if any(relic["id"] in {"Singing Bowl", "Prayer Wheel", "Question Card", "Busted Crown"}
               for relic in game["relics"]):
            return None
        if set(kinds) <= {"GOLD", "STOLEN_GOLD", "CARD", "POTION"} and len(kinds) == len(set(kinds)):
            return "ordinary_first_act_combat_rewards" if "STOLEN_GOLD" not in kinds else "stolen_gold_combat_rewards"
    elif room == "MonsterRoomBoss":
        if set(kinds) <= {"GOLD", "CARD", "POTION"} and len(kinds) == len(set(kinds)):
            return "first_act_boss_combat_rewards"
    elif room == "EventRoom":
        if set(kinds) <= {"POTION"} and 0 < len(kinds) <= 2:
            return "event_potion_rewards"
        # The empty event reward page can also have only proceed and belt
        # controls. Require the original reward screen to mark it empty.
        if not claims and capture["public_ui"]["fields"].get("has_taken_all") is True:
            return "empty_event_rewards"
    elif room == "TreasureRoom":
        if not claims:
            return "empty_treasure_rewards"
        if set(kinds) <= {"GOLD", "RELIC", "SAPPHIRE_KEY"} and len(kinds) == len(set(kinds)):
            key = next((item["object"] for item in claims if item["reward_type"] == "SAPPHIRE_KEY"), None)
            if key is None or ("RELIC", key) in identities:
                return "treasure_linked_reward_choices"
    elif room == "TreasureRoomBoss":
        if (set(kinds) <= {"RELIC"} and len(kinds) <= 3
                and any(relic["id"] == "Calling Bell" for relic in game["relics"])):
            return "calling_bell_relic_rewards"
    return None
