"""Read the original settled single-card discard interaction."""


def selection(raw, capture):
    game = raw["game_state"]
    ui = capture["public_ui"]
    rule = capture["independent_legal_actions"]
    if (game["screen_type"] != "HAND_SELECT" or game["room_phase"] != "COMBAT"
            or raw["ready_for_command"] is not True or capture["stable_decision"] is not True
            or capture["screen_up"] is not True or rule["boundary"]["admissible"] is not True
            or ui["kind"] != "HAND_SELECT" or ui["status"] != "captured"
            or ui["decision_boundary"] is not True or ui["coverage_gaps"]):
        return None
    view = game["screen_state"]
    native = ui["fields"]["selection"]
    selected = view["selected"]
    if (view["max_cards"] != 1 or view["can_pick_zero"] is not False or len(selected) > 1
            or native["selection_reason"] != "Discard" or native["num_to_select"] != 1
            or any(native[key] is not False for key in ("up_to", "any_number", "can_pick_zero"))):
        return None
    objects = [(card["uuid"], card["id"], card["upgrades"]) for card in selected]
    if objects != [(card["uuid"], card["id"], card["times_upgraded"]) for card in native["selected"]]:
        return None
    return selected


def live_targets(game, capture):
    bridge = game["combat_state"]["monsters"]
    native = capture["monsters"]
    if not 0 < len(bridge) == len(native) <= 7:
        return None
    for enemy, witness in zip(bridge, native, strict=True):
        if ((enemy["id"], enemy["current_hp"], enemy["max_hp"]) != (witness["id"], witness["hp"], witness["max_hp"])
                or enemy["current_hp"] <= 0 or enemy["is_gone"] or enemy["half_dead"]
                or any(witness[key] for key in ("is_dead", "is_dying", "half_dead", "is_escaping", "escaped"))):
            return None
    return list(range(len(bridge)))


def selected_click(raw, capture):
    chosen = selection(raw, capture)
    if not chosen or "click" not in raw["available_commands"]:
        return None
    card = chosen[0]
    hitboxes = capture["public_ui"].get("visible_controls_v1", {}).get("selected_hand_hitboxes")
    if hitboxes is not None and (len(hitboxes) != 1 or hitboxes[0]["uuid"] != card["uuid"]):
        return None
    # The single-card discard picker moves this same object back to the hand
    # when its selected card is clicked after the entrance animation.
    return {"type": "unchoose", "slot": 0, "object_uuid": card["uuid"], "object_id": card["id"]}
