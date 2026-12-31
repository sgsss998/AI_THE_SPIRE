"""Map typed, same-capture simulator choices to the canonical A189 audit interface."""
from dataclasses import dataclass

from .interface import InterfaceMismatch
from .observation import schema


@dataclass(frozen=True)
class ActionBinding:
    policy_id: int
    simulator_id: int
    operation: str
    # For choices, the corresponding row of the 64-row OBS4 choices block.
    # This preserves occurrence identity even for duplicate card names/IDs.
    choice_row: int | None = None


_HAND_TASKS = {"DISCARD", "RETAIN", "GAMBLE", "EXHAUST_MANY", "FORETHOUGHT_MANY"}
_EVENT_KINDS = {"EVENT_OPTION", "NEOW_OPTION"}
_COMBAT_REWARD_ROOMS = {"MONSTER", "ELITE", "BOSS"}


def _bind(row, policy, operation):
    return ActionBinding(policy, row["sim_action"], operation, row["slot"])


def _dense(rows, operation):
    return [_bind(row, 110 + index, operation)
            for index, row in enumerate(rows) if row["legal"]]


def _hand(rows, selection, mask):
    selected = selection["selected_original_slots_in_order"]
    slots = {row["slot"] for row in rows}
    if (len(selected) != len(set(selected)) or len(selected) > 10
            or not slots.issuperset(selected)
            or any(row["kind_name"] != "CARD" for row in rows)):
        raise InterfaceMismatch("HAND selection and same-capture candidate rows disagree")
    remaining = [row for row in rows if row["slot"] not in selected]
    result = _dense(remaining, "select_hand_card")
    by_slot = {row["slot"]: row for row in rows}
    for index, slot in enumerate(selected):
        if by_slot[slot]["legal"]:
            result.append(_bind(by_slot[slot], 179 + index, "unselect_hand_card"))
    if mask[145]:
        result.append(ActionBinding(172, 145, "confirm_hand_selection"))
    return result, ()


def _rewards(rows, room):
    # Monster/elite/boss combat reward lists use gold, relic, key, potion,
    # then card bundles. Individual card offers in a bundle belong to a
    # subsequent native screen and have no direct "open bundle" A146 step.
    if room not in _COMBAT_REWARD_ROOMS:
        return [], ("reward_page_requires_source_context",)
    groups = {kind: [r for r in rows if r["kind_name"] == kind]
              for kind in ("GOLD", "RELIC", "KEY", "POTION", "CARD", "SINGING_BOWL", "SKIP")}
    if sum(map(len, groups.values())) != len(rows) or len(groups["SKIP"]) != 1:
        return [], ("unrecognized_reward_layout",)
    result = []
    if groups["SKIP"][0]["legal"]:
        result.append(_bind(groups["SKIP"][0], 171, "proceed_from_rewards"))
    if len(groups["GOLD"]) > 1:
        # getAllRewardActions supplies idx1=0 on every GOLD action. The
        # observation can describe the second amount while execution takes 0.
        return result, ("multiple_gold_rows_do_not_bind_distinct_acquisitions",)
    direct = [r for kind in ("GOLD", "RELIC", "KEY", "POTION") for r in groups[kind]]
    result.extend(_dense(direct, "claim_reward"))
    gaps = ("card_reward_bundle_needs_two_ui_decisions",) if groups["CARD"] or groups["SINGING_BOWL"] else ()
    return result, gaps


def dynamic_bindings(frame):
    metadata = frame.supplement.choice_metadata
    if metadata is None or metadata["packet_sha256"] != frame.supplement.expectation.packet_sha256:
        raise InterfaceMismatch("Missing choice metadata from the same capture")
    rows = metadata["choices"]
    mask = frame.backend_mask
    for i, row in enumerate(rows):
        if (row["slot"] != i or row["source_ref"]["public_slot"] != i
                or row["sim_action"] != 81 + i or bool(row["legal"]) != bool(mask[81+i])):
            raise InterfaceMismatch("Choice source, slot or mask differs from its frame")
    descriptions = [row for row in rows if row["described"]]
    if len(descriptions) > 60:
        return [], ("over_60_displayed_candidates",)
    if frame.done or not rows:
        return [], ()
    if any(r["legal"] and not r["described"] for r in rows):
        return [], ("legal_choice_has_no_public_description",)
    containers = {r["source_ref"]["container"] for r in descriptions}
    kinds = {r["kind_name"] for r in descriptions}
    selection = metadata["selection"]
    task = selection["task_name"]
    if containers == {"bc.cards.hand"} and selection["multi_task"] and task in _HAND_TASKS:
        return _hand(descriptions, selection, mask)
    if task in {"DISCOVERY", "CODEX", "FOREIGN_INFLUENCE"} and containers <= {"displayed_card_offers", "displayed_skip"}:
        offers = [r for r in descriptions if r["source_ref"]["container"] == "displayed_card_offers"]
        skips = [r for r in descriptions if r["source_ref"]["container"] == "displayed_skip"]
        if len(offers) != 3 or len(skips) > 1 or any(r["kind_name"] != "CARD" for r in offers) or any(r["kind_name"] != "SKIP" for r in skips):
            return [], ("unexpected_discovery_offer_layout",)
        return _dense(offers, "select_offered_card") + [_bind(r, 177, "skip_offers") for r in skips if r["legal"]], ()
    if containers == {"displayed_map_options"} and kinds == {"MAP_NODE"}:
        return _dense(descriptions, "choose_map_node"), ()
    if containers == {"displayed_event_options"} and kinds <= _EVENT_KINDS:
        return _dense([r for r in descriptions if r["legal"]], "choose_event_option"), ()
    if containers == {"displayed_rest_options"} and kinds == {"REST_OPTION"}:
        # CampfireUI appends Recall after the relic buttons. The simulator
        # gives Recall slot 2 and uses slot 6 to proceed with no other option.
        by_slot = {r["slot"]: r for r in descriptions if r["legal"]}
        if set(by_slot) == {6}:
            return [_bind(by_slot[6], 171, "proceed_from_rest")], ()
        order = (0, 1, 3, 4, 5, 2)
        if not set(by_slot) <= set(order):
            return [], ("unrecognized_rest_options",)
        return _dense([by_slot[i] for i in order if i in by_slot], "choose_rest_option"), ()
    if containers == {"displayed_treasure_options"} and kinds == {"OPEN_CHEST", "SKIP"}:
        return [_bind(r, 110 if r["kind_name"] == "OPEN_CHEST" else 171,
                      "open_chest" if r["kind_name"] == "OPEN_CHEST" else "proceed_from_chest")
                for r in descriptions if r["legal"]], ()
    if containers == {"displayed_reward_actions"}:
        value = frame.state.blocks["global"][0]["room"]
        room = next((k for k,v in schema()["enums"]["Room"].items() if v == value), None)
        return _rewards(descriptions, room)
    if containers == {"displayed_boss_relic_options"} and kinds <= {"RELIC","SKIP"}:
        relics = [r for r in descriptions if r["kind_name"] == "RELIC"]
        skip = [r for r in descriptions if r["kind_name"] == "SKIP" and r["legal"]]
        if any(r["legal"] for r in relics):
            # In the native picker skip goes back to the open chest. A146
            # immediately leaves the chest; these are distinct decisions.
            return _dense(relics, "choose_boss_relic"), ("boss_chest_skip_and_proceed_are_separate",)
        return [_bind(r, 171, "proceed_from_boss_chest") for r in skip], ()
    return [], ("unresolved_choice_boundary:" + (task or ",".join(sorted(containers))),)
