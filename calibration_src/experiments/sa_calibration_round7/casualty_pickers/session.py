"""Keep physical potion choices available after an earlier monster death."""
from dataclasses import replace

from silent_env.interface import InterfaceMismatch
from ..death_family import session as family
from ..liquid_memories.single import session as memories
from ..selection_inventory.residual_potions.session import Kernel
from ..combat_edges.residual.session import TYPES


def pending(engine, frame):
    raw = engine._raw
    if (raw is None or frame.done or frame.page != 'DELEGATED' or not frame.supported_actions[172]
            or raw.engine_steps != frame.engine_steps or raw is not engine._source._current
            or not raw.hand_order.active or raw.choice_metadata['selection']['task_name'] != 'RETAIN'
            or not engine._hand_potion_tags):
        return None
    effects = [a for a in Kernel.queue(engine._source._env) if a]
    if len(effects) != 1 or effects[0] % 6 or TYPES.get(effects[0] // 6) not in ('SKILL','POWER','ATTACK'):
        return None
    witness = family.r3.ordinary.observer().inspect(engine._source._env)
    corpses = family.casualties(frame,witness)
    if not corpses or corpses[1] or witness['input'] != 2 or not witness['queue']:
        return None
    return frame, engine._source._env, effects[0] // 6, witness, corpses


def offer(engine, raw, frame, wire):
    v = frame.state.vector
    selection = raw.choice_metadata['selection']
    choices = raw.choice_metadata['choices']
    if (selection['task_name'] != 'DISCOVERY' or not selection['combat_select_active'] or selection['multi_task']
            or selection['pick_count'] != 1 or raw.hand_order.active or len(raw.hand_order.remaining) >= 10
            or len(choices) != 4 or any(v[346:706]) or any(Kernel.queue(engine._source._env))):
        return False
    expected = ((110,81,0,'select_offered_card'),(111,82,1,'select_offered_card'),
                (112,83,2,'select_offered_card'),(177,84,3,'skip_offers'))
    if tuple((b.policy_id,b.simulator_id,b.choice_row,b.operation) for b in raw.bindings) != expected:
        return False
    if ([i for i,b in enumerate(raw.backend_mask) if b] != [81,82,83,84]
            or [i for i,b in enumerate(frame.supported_actions) if b] != [110,111,112,177]):
        return False
    for j,row in enumerate(choices):
        start = 322 + j*6
        values = v[start:start+6]
        ref = row['source_ref']
        if (not row['described'] or not row['legal'] or not engine._source._env.is_valid(81+j)
                or row['slot'] != j or row['sim_action'] != 81+j or ref['public_slot'] != j
                or ref['base_offset'] != start or values[5] != 1 or values[1:5] != tuple(row['parameters'])):
            return False
        if j == 3:
            return (row['kind_name'] == 'SKIP' and ref['container'] == 'displayed_skip'
                    and values == (6,0,0,0,0,1) and len({v[323+6*i] for i in range(3)}) == 3)
        card = row['card_identity']
        index = int(values[1]) - 1
        if (values[0] != 1 or not 0 <= index < len(engine._source._backend.CARD_IDS)
                or card['observation_id'] != index+1 or card['native_id'] != engine._source._backend.CARD_IDS[index]
                or family.schema()['native_card_types'][str(index)] != TYPES[wire]
                or ref['container'] != 'displayed_card_offers' or row['kind_name'] != 'CARD'):
            return False
    return False


def physical_memory(engine, raw, frame, before, action):
    if type(action) is not int or not 70 <= action < 75 or before.page != 'DELEGATED':
        return False
    a = before.state.vector
    if a[17+action-70] != memories.POTION or not before.supported_actions[action]:
        return False
    proof = getattr(engine,'_single_memory',None)
    if not proof or proof[0] is not raw or raw.choice_metadata['selection']['task_name'] != 'LIQUID_MEMORIES_POTION':
        return False
    hand,pile = memories.objects(engine._source._env)
    return ((hand,pile) == proof[1:] and len(hand)<10 and 2<=len(pile)<=60
            and [i for i,on in enumerate(frame.supported_actions) if on] == list(range(110,110+len(pile)))
            and [i for i,on in enumerate(raw.backend_mask) if on] == list(range(81,81+len(pile))))


def attach(owner):
    layer = owner
    while not isinstance(layer,family.r3.TransitionSession):
        layer = next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
        if layer is None: raise InterfaceMismatch('Missing combat settlement')
    pages = layer.pages
    if pages._source is not None or getattr(pages,'_casualty_potion_pickers',False):
        raise InterfaceMismatch('Install once before first combat')
    previous = pages._publish
    queued = None

    def publish(frame):
        nonlocal queued
        before = pages._source
        action = getattr(pages,'_last_action',None)
        proof = queued
        result = previous(frame)
        engine = pages._backing
        queued = pending(engine,frame)
        v = frame.state.vector
        if (pages.phase != family.r3.phase.UNKNOWN or before is None or before.done or frame.done
                or frame.engine_steps != before.engine_steps+1 or v[3:8] != before.state.vector[3:8]
                or v[5:8] != (20,9,1) or any(v[17:22]) or frame.action_gaps
                or frame.policy_mask != frame.supported_actions or pages._source is not frame):
            return result
        raw = engine._raw
        if (raw is None or raw is not engine._source._current or frame.engine_steps != raw.engine_steps
                or raw.raw_base[993:1253] != v[993:1253] or raw.packet_sha256 != raw.choice_metadata['packet_sha256']):
            return result
        witness = family.r3.ordinary.observer().inspect(engine._source._env)
        settled = family.casualties(frame,witness)
        if witness['input'] != 2:
            return result
        if frame.page == memories.PAGE:
            if not settled or settled[1] or witness['queue'] != 0 or not physical_memory(engine,raw,frame,before,action): return result
        elif frame.page == 'DELEGATED':
            if (action != 172 or not proof or proof[0] is not before or proof[1] is not engine._source._env
                    or witness['queue'] != 1 or not witness['turn_ended'] or not offer(engine,raw,frame,proof[2])): return result
            preserved = ('rows','physical_order','in_battle','undecided','over','alive','turn','card_queue','end_queued','has_horn','has_specimen')
            if (any(witness[k]!=proof[3][k] for k in preserved)
                    or before.state.vector[993:1253]!=v[993:1253]):
                return result
            settled = proof[4]
        else:
            return result
        values = list(result.state.vector)
        for j in settled[0]:
            start = 993+52*j
            if before.state.vector[start:start+3] == v[start:start+3]:
                values[start+10:start+52] = [0]*42
        pages.phase = family.r3.phase.CLEAR
        pages._current = replace(result,state=replace(result.state,vector=tuple(values)),
                                 supported_actions=frame.supported_actions,policy_mask=frame.policy_mask,action_gaps=())
        return pages._current

    pages._publish = publish
    pages._casualty_potion_pickers = True
    return owner
