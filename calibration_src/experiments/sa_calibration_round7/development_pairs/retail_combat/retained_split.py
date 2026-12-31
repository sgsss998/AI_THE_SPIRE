"""Preserve the original Slime Boss and both children when Well-Laid Plans interrupts end turn."""
from dataclasses import replace
from ...combat_rewards import split_boss as boss
from ...combat_edges.last_stops.choices import session as cards
from ...death_family import session as fight


def decision_pages(owner):
    node = owner
    while not isinstance(node, fight.r3.TransitionSession):
        node = next((vars(node)[key] for key in ('delegate', 'base', 'owner', '_owner') if key in vars(node)), None)
        if node is None:
            raise ValueError('Missing battle transition publisher')
    if node.pages._source is not None:
        raise ValueError('Attach before the first decision')
    return node.pages


def retained_menu(engine, frame):
    raw = engine._raw
    selection = raw.choice_metadata['selection']
    if (raw is not engine._source._current or frame.engine_steps != raw.engine_steps or
            not raw.hand_order.active or selection['task_name'] != 'RETAIN' or
            not selection['multi_task'] or not selection['can_pick_zero'] or
            selection['pick_count'] != 1 or selection['input_state'] != 2 or
            raw.packet_sha256 != raw.choice_metadata['packet_sha256']):
        return None
    piles = cards.cards(engine)
    selected = tuple(selection['selected_original_slots_in_order'])
    if len(selected) > 1 or any(i < 0 or i >= len(piles[0]) for i in selected):
        return None
    return piles, selected


def attach(owner):
    pages = decision_pages(owner)
    previous = pages._publish
    pending = None

    def publish(frame):
        nonlocal pending
        before = pages._source
        action = getattr(pages, '_last_action', None)
        out = previous(frame)
        old, pending = pending, None
        if before is None or before.done or frame.done or before.page != 'DELEGATED' or frame.page != before.page:
            return out
        a, b = before.state.vector, frame.state.vector
        if a[3:10] != b[3:10] or a[4:9] != (1, 20, 9, 1, 7) or frame.engine_steps != before.engine_steps + 1:
            return out
        engine = pages._backing
        first = boss.ROWS(a)[0]
        if first[0] != boss.PARENT or first[7] != boss.SPLIT_INTENT or first[1] > first[2] // 2 or not first[1]:
            return out
        menu = retained_menu(engine, frame)
        if menu is not None and a[993:1253] == b[993:1253] and a[902] == b[902]:
            piles, selected = menu
            if action == 170 and before.supported_actions[170] and not selected:
                pending = (before, piles, selected)
            elif old and (110 <= action < 120 or 179 <= action < 189) and old[1] == piles:
                pending = (old[0], piles, selected)
            return out
        if old is None or action != 172 or not before.supported_actions[172] or not out.action_gaps:
            return out
        opened, piles, selected = old
        hand = cards.cards(engine)[0]
        if opened.state.vector[993:1253] != a[993:1253] or any(piles[0][i] not in hand for i in selected):
            return out
        # Only selection inputs occurred between the observed end-turn and this commit.
        # Use the battle-rule check on the adjacent rules ticks, omitting UI-only ticks.
        turn = replace(opened, engine_steps=before.engine_steps)
        mark = boss.split_receipt(turn, frame, None, 170)
        if not mark or frame.action_gaps or frame.supported_actions != frame.policy_mask:
            return out
        env = engine._source._env
        raw = engine._raw
        state = fight.r3.ordinary.observer().inspect(env)
        if (raw is not engine._source._current or raw.engine_steps != frame.engine_steps or
                raw.raw_base[993:1253] != b[993:1253] or state['steps'] != frame.engine_steps or
                state['physical_order'] != [0, -1, 2] or state['input'] != 1 or state['alive'] != 2 or
                not state['undecided'] or not state['in_battle'] or
                any(state[k] for k in ('over', 'queue', 'card_queue', 'end_queued', 'turn_ended', 'has_horn', 'has_specimen'))):
            return out
        for entity, row, name in zip(state['rows'], boss.ROWS(b)[:3], ('SPIKE_SLIME_L', 'INVALID = 0', 'ACID_SLIME_L'), strict=True):
            if (entity['id'] != name or (entity['hp'], entity['max'], entity['block']) != row[1:4] or
                    bool(row[6]) != entity['targetable'] or entity['powers'] or
                    any(entity[k] for k in ('escaping', 'half_dead', 'will_escape'))):
                return out
        if not fight.checked_bindings(frame, raw, env, {1}, False):
            return out
        values = list(out.state.vector)
        values[1045:1097] = mark[1]
        pages._split_boss_row = mark
        pages.phase = fight.r3.phase.CLEAR
        pages._current = replace(out, state=replace(out.state, vector=tuple(values)),
                                 supported_actions=frame.supported_actions, policy_mask=frame.policy_mask, action_gaps=())
        return pages._current

    pages._publish = publish
    return owner
