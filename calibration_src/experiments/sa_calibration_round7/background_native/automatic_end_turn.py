"""Bind original end-turn card effects without inventing additional player actions."""

END_TURN_CARDS = {"Doubt": "CURSE", "Decay": "CURSE", "Burn": "STATUS"}


def receipt(record, callbacks, replay):
    if (record["command"] != "end" or record["aid"] != 170 or not callbacks
            or replay.get("public_action") != 170 or replay.get("status") != "executed"
            or replay.get("incidental_actions") or replay.get("before") or replay.get("after")):
        return None

    before, after = (record[k]["raw"]["game_state"] for k in ("before", "after"))
    combat = before.get("combat_state")
    if (before["screen_type"] != "NONE" or not combat
            or (before["floor"], before["act"]) != (after["floor"], after["act"])):
        return None
    if after["screen_type"] == "GAME_OVER":
        if after["current_hp"] != 0:
            return None
    elif after["screen_type"] != "NONE" or (after.get("combat_state") or {}).get("turn") != combat["turn"] + 1:
        return None

    hand = combat["hand"]
    cards = [c for c in hand if c["id"] in END_TURN_CARDS]
    positions = [c["uuid"] for c in hand]
    if (len(positions) != len(set(positions)) or len(cards) != len(callbacks)
            or any(c["is_playable"] or c["cost"] != -2 or c["has_target"] for c in cards)):
        return None

    confirmed = []
    for original, (sequence, event) in zip(cards, callbacks, strict=True):
        card, position, target = (event[k] for k in ("card", "hand_position", "target"))
        index = positions.index(original["uuid"])
        if (event["schema"] != "native-invocation-v1" or event["source"] != "AbstractPlayer.useCard"
                or event["phase"] != "before_native_method" or event["screen"] != "NONE"
                or (event["floor"], event["act"], event["turn"]) !=
                    (before["floor"], before["act"], combat["turn"])
                or event["energy_on_use_argument"] != 0
                or card["status"] != "native_argument" or card["uuid"] != original["uuid"]
                or card["id"] != original["id"] or card["upgrades"] != original["upgrades"]
                or card["type"] != END_TURN_CARDS[original["id"]] or card["target_type"] != "NONE"
                or card["dont_trigger_on_use"] is not True or card["is_in_autoplay"] is not False
                or position["status"] != "matched_by_object_identity" or position["index_base"] != 0
                or position["index"] != index or target["kind"] != "none" or target["status"] != "null_argument"):
            return None
        positions.pop(index)
        confirmed.append({"sequence": sequence, "uuid": card["uuid"], "card": card["id"],
                          "upgrades": card["upgrades"], "hand_slot": index})
    return {"index": record["index"], "action": 170, "callbacks": confirmed,
            "hp_after": after["current_hp"], "next_screen": after["screen_type"]}
