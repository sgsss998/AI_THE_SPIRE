"""Allow additional physical picks while discarding two cards after a verified Angry death."""
from dataclasses import replace

from ...bonfire_colorless.mixed_hand.selection import project, REPLACEMENT
from ..angry_deaths import session as previous


def attach(owner):
    pages = previous.decision_pages(owner)
    lower = pages._publish
    engine = pages._backing
    certified = None

    def publish(frame):
        nonlocal certified
        origin, certified = certified, None
        before = pages._source
        result = lower(frame)
        vector = frame.state.vector
        raw = engine._raw
        if (frame.done or frame.page != 'DELEGATED' or vector[5:8] != (20, 9, 1)
                or any(vector[17:22]) or not raw or raw is not engine._source._current
                or raw.engine_steps != frame.engine_steps or not raw.hand_order.active):
            return result
        selected = raw.hand_order.selected
        request = raw.choice_metadata['selection']
        if (request['task_name'] != 'DISCARD' or request['pick_count'] not in (1, 2)
                or request['can_pick_zero'] or request['can_pick_any_number']
                or not request['combat_select_active'] or not request['multi_task']):
            return result
        witness = previous.battle.r3.ordinary.observer().inspect(engine._source._env)
        dead = previous.separate(frame, witness)
        if not dead or dead[1] or witness['input'] != 2 or witness['queue'] not in (0,1,2):
            return result
        if not any(witness['rows'][j]['id'] == 'MAD_GREMLIN' for j in dead[0]):
            return result
        ident = (vector[3:10], vector[993:1253], tuple(vector[1253+i*6:1253+i*6+5] for i in range(10)))
        if not selected:
            if result.policy_mask == result.supported_actions and not result.action_gaps and any(result.supported_actions):
                certified = (frame, ident, result.state.vector[993:1253])
            return result
        if (origin is None or origin[0] is not before or origin[1] != ident
                or result.action_gaps != ('death_boundary_unknown',) or any(result.supported_actions)
                or frame.action_gaps or frame.policy_mask != frame.supported_actions):
            return result
        if request['pick_count'] == 1:
            # Upper HandSwap independently binds every valid one-click replacement
            # by unselecting and then selecting the actual physical hand slot.
            if (len(selected) != 1 or not previous.battle.checked_bindings(frame, raw, engine._source._env, set(dead[0]), True)
                    or {a for a, on in enumerate(frame.supported_actions) if on} != {172, 179}):
                return result
            verified = replace(frame, policy_mask=None, action_gaps=(REPLACEMENT,))
        else:
            verified = project(replace(frame, policy_mask=None, action_gaps=(REPLACEMENT,)), engine)
            if verified.policy_mask != frame.supported_actions or verified.action_gaps:
                return result
        state = list(result.state.vector)
        state[993:1253] = origin[2]
        pages.phase = previous.battle.r3.phase.CLEAR
        pages._current = replace(result, state=replace(result.state, vector=tuple(state)),
                                 supported_actions=verified.supported_actions, policy_mask=verified.policy_mask,
                                 action_gaps=verified.action_gaps)
        certified = (frame, ident, origin[2])
        return pages._current

    pages._publish = publish
    return owner
