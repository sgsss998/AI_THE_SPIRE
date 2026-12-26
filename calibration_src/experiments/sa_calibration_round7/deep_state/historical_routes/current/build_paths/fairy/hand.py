"""Keep mandatory physical discards usable beside a fallen Cultist and an optional Fairy."""
from dataclasses import replace
from experiments.sa_calibration_round7.selection_inventory import belt
from . import session as combat
from ...awakened import session as cultists


def menu(frame, raw, kernel):
    selection = raw.choice_metadata['selection']
    order = raw.hand_order
    if not (order.active and selection['combat_select_active'] and selection['multi_task']
            and selection['input_state'] == 2 and selection['task_name'] == 'DISCARD'
            and selection['pick_count'] in (1, 2, 3) and 1 <= len(order.all) <= 10
            and len(set(order.all)) == len(order.all) and combat.belt(frame)):
        return False
    permissions = belt.menu(frame, raw)
    if permissions is None:
        return False
    drops, drinks, complete = permissions
    physical = {binding.policy_id for binding in raw.bindings}
    shown = {i for i, bit in enumerate(frame.supported_actions) if bit}
    if not complete or drinks or len(drops) != 1 or physical & drops or shown != physical | drops:
        return False
    card_frame = replace(frame, supported_actions=tuple(i in physical for i in range(len(frame.supported_actions))))
    return combat.FIGHT.checked_bindings(card_frame, raw, kernel, set(), True)


def attach(owner):
    node = owner
    while not isinstance(node, combat.FIGHT.r3.TransitionSession):
        node = next((vars(node)[k] for k in ('delegate','base','owner','_owner') if k in vars(node)), None)
        if node is None:
            raise RuntimeError('Missing combat settlement')
    pages = node.pages
    previous = pages._publish
    if pages._source is not None or getattr(pages, '_awakened_discard_fairy', False):
        raise RuntimeError('Install once before combat')

    def publish(frame):
        before = pages._source
        result = previous(frame)
        vector = frame.state.vector
        if (before is None or frame.done or frame.page != 'DELEGATED' or vector[4:9] != (3,20,9,1,7)
                or before.state.vector[3:10] != vector[3:10] or frame.action_gaps
                or frame.policy_mask != frame.supported_actions or result.action_gaps != ('death_boundary_unknown',)
                or any(result.supported_actions)):
            return result
        engine = pages._backing
        raw = engine._raw
        if (raw is not engine._source._current or raw.engine_steps != frame.engine_steps
                or raw.raw_base[993:1253] != vector[993:1253] or not menu(frame, raw, engine._source._env)):
            return result
        witness = combat.FIGHT.r3.ordinary.observer().inspect(engine._source._env)
        if (tuple(m['id'] for m in witness['rows']) != cultists.NAMES
                or not witness['rows'][2]['targetable'] or witness['input'] != 2
                or not 1 <= witness['queue'] <= 3):
            return result
        pair = cultists.CHECK(frame, witness)
        if not pair or pair[1]:
            return result
        values = list(result.state.vector)
        for casualty in pair[0]:
            idx = 993 + 52*casualty
            if before.state.vector[idx:idx+3] == vector[idx:idx+3]:
                values[idx+10:idx+52] = [0]*42
        pages.phase = combat.FIGHT.r3.phase.CLEAR
        pages._current = replace(result, state=replace(result.state, vector=tuple(values)),
                                 supported_actions=frame.supported_actions, policy_mask=frame.policy_mask, action_gaps=())
        return pages._current
    pages._publish = publish
    pages._awakened_discard_fairy = True
    return owner
