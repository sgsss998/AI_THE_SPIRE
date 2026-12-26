"""Check the native draw order without adding hidden information to the policy."""

from collections import Counter

from ..combat_edges.last_stops.choices.session import cards


def compare(snap, capture, frame, engine):
    raw = snap["raw"]
    physical = capture["public_ui"].get("visible_controls_v1", {}).get("draw_pile_bottom_to_top")
    game = raw["game_state"]
    combat = game.get("combat_state")
    if (physical is None or not combat or not frame.state.vector[7]
            or not raw["ready_for_command"] or not capture["stable_decision"]):
        return {}

    coordinates = ("id", "upgrades", "uuid")
    if Counter(tuple(card[key] for key in coordinates) for card in physical) != Counter(
            tuple(card[key] for key in coordinates) for card in combat["draw_pile"]):
        raise ValueError("Original draw order and bridge card instances differ")
    if frame.engine_steps != engine._source._env.steps:
        raise ValueError("Draw order belongs to a different simulator frame")

    card_ids = engine._source._backend.CARD_IDS
    original = [(card["id"], card["upgrades"]) for card in physical]
    model = [(card_ids[card[0] - 1], card[2]) for card in cards(engine)[2]]
    result = {"physical_draw_order": (original, model)}

    # The existing public projection carries the top instance only once its
    # availability field marks it known.
    top_id, top_level, known = frame.state.vector[3118:3121]
    if known == 2:
        result["known_draw_top"] = (
            original[-1] if original else None,
            (card_ids[int(top_id) - 1], int(top_level)) if top_id else None,
        )
    return result
