"""Expose the single actual Automaton before either original Bronze Orb exists."""
from dataclasses import replace

from ...death_family import session as family
from ..gremlin_leader.session import Session as PhysicalRows, target_id
from silent_env.interface import InterfaceMismatch


def opening(frame, engine):
    v = frame.state.vector
    if frame.done or v[4:9] != (2, 20, 9, 1, 7):
        return False
    raw = engine._source._current
    if raw is None or raw is not engine._raw or raw.engine_steps != frame.engine_steps:
        return False
    rows = family.r3.ordinary.rows(v)
    if rows[1][0] != family.MONSTERS["BRONZE_AUTOMATON"] + 1 or rows[0][2] or rows[2][2]:
        return False
    witness = family.r3.ordinary.observer().inspect(engine._source._env)
    actors = witness["rows"]
    if (witness["steps"] != frame.engine_steps or not witness["in_battle"]
            or witness["turn"] != 0 or witness["physical_order"] != [1]
            or witness["alive"] != 1 or len(actors) != 3 or raw.raw_base[993:1253] != v[993:1253]):
        return False
    for i in (0, 2):
        if (actors[i]["id"] != "INVALID = 0" or actors[i]["targetable"]
                or any(actors[i][k] for k in ("hp", "max", "block", "half_dead", "escaping", "will_escape"))):
            return False
    actor = actors[1]
    return (actor["id"] == "BRONZE_AUTOMATON" and actor["targetable"] and actor["hp"] > 0
            and (actor["hp"],actor["max"],actor["block"]) == rows[1][1:4] and rows[1][6] == 1)


def attach(owner, engine):
    if not isinstance(owner, PhysicalRows):
        raise InterfaceMismatch("Expected a session that can map physical enemy positions")
    layer = owner
    while not isinstance(layer, family.r3.TransitionSession):
        layer = next((vars(layer)[k] for k in ("delegate", "base", "owner") if k in vars(layer)), None)
        if layer is None:
            raise InterfaceMismatch("Missing combat decision owner")
    pages = layer.pages
    if layer._frame is not None or getattr(pages, "_bronze_opening", False):
        raise InterfaceMismatch("Install once before reset")
    previous = pages._publish
    outer = owner._publish
    projected = False

    def publish(frame):
        nonlocal projected
        result = previous(frame)
        projected = opening(frame, engine)
        if not projected or frame.page != "DELEGATED" or frame.action_gaps or frame.policy_mask != frame.supported_actions:
            return result
        witness = family.r3.ordinary.observer().inspect(engine._source._env)
        raw = engine._source._current
        hand = witness["input"] == 2 and raw.hand_order.active
        normal = witness["input"] == 1 and not witness["queue"]
        if (pages._source is not frame or not witness["undecided"] or witness["over"] or not (hand or normal)
                or any(witness[k] for k in ("card_queue", "end_queued", "turn_ended"))
                or not family.checked_bindings(frame, raw, engine._source._env, {0,2}, hand)):
            return result
        partial = hand and bool(raw.hand_order.selected)
        pages.phase = family.r3.phase.CLEAR
        pages._current = replace(result, supported_actions=frame.supported_actions,
                                 policy_mask=None if partial else frame.supported_actions,
                                 action_gaps=("additional_hand_replacement_unverified",) if partial else ())
        return pages._current

    def project(frame):
        result = outer(frame)
        if not projected:
            return result
        v = list(result.state.vector)
        v[993:1253] = v[1045:1097] + [0] * 208
        v[1770] = 1
        if any(v[3122:3127]):
            raise InterfaceMismatch("Unexpected thief purse in Bronze Automaton battle")
        binding = {target_id(a, [1]): b for a, b in owner._bindings.items()}
        if None in binding or len(binding) != len(owner._bindings):
            raise InterfaceMismatch("Invalid Automaton physical target")
        owner._bindings = binding
        mask = tuple(i in binding for i in range(len(result.supported_actions)))
        owner._public = replace(result, state=replace(result.state, vector=tuple(v)),
                                supported_actions=mask, policy_mask=mask if result.policy_mask is not None else None)
        return owner._public

    pages._publish = publish
    pages._bronze_opening = True
    owner._publish = project
    return owner
