"""Bind an original colorless stock position and check the actual card, price, deck and generators."""
from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from tempfile import TemporaryDirectory
import json
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError
from ...death_family.thief_rewards.observation.build import build
from ...late_shops.courier.training import session as green
from . import prediction

store = green.store
OP = 'r7_courier_colorless_card'
HELD = frozenset(store.stock.relic_id(name) for name in json.loads((prediction.HERE/'HELD.json').read_text()))


@lru_cache
def kernel():
    with TemporaryDirectory() as temp:
        return build(temp, prediction.HERE/'process.cpp', '_r7_courier_colorless_purchase')


def expected(src, vector, slot, tracker):
    env = src._env
    row = store.row_at(vector,slot)
    held = set(dict(store.stock.relics(vector)))
    if (slot not in (5,6) or row[0] != 1 or not 0 < row[3] <= vector[2] or not 0 < vector[22] < 60
            or green.COURIER not in held or not held <= HELD or row[2] != 0):
        return None
    face = src._backend.CARD_IDS[int(row[1])-1]
    if not any(face in choices for choices in prediction.OPTIONS.values()):
        return None
    words, audible = tracker.state(env)
    raw = green.supplies.reader().snapshot(env)
    if words is None or tuple(raw['math'][1:]) != tuple(words):
        return None
    card = green.card_reader().random_state(env)
    calls,a,b = raw['merchant']
    predicted = prediction.replacement(card[:3],(a,b,calls))
    first,second,draws = prediction.presentation(words,audible)
    return dict(old=raw, wanted=predicted, words=tuple(words), audible=audible,
                math=(raw['math'][0]+draws,first,second), gold=int(vector[2]-row[3])+(9 if green.FISH in held else 0),
                step=env.steps, face=face)


def matches(backend, before, after, slot, probe, env):
    row = store.row_at(before,slot)
    physical = green.supplies.reader().snapshot(env)
    for name in ('card','merchant'):
        calls,a,b = physical[name]
        if (a,b,calls) != probe['wanted'][name]:
            return False
    if tuple(physical['math']) != probe['math'] or any(physical[k] != v for k,v in probe['old'].items() if k not in ('card','merchant','math')):
        return False
    left,right = store.stock.stock(before),store.stock.stock(after)
    replacement = right[slot]
    return (replacement[0] == 1 and 0 < replacement[1] <= len(backend.CARD_IDS)
            and backend.CARD_IDS[int(replacement[1])-1] == probe['wanted']['name']
            and replacement[2:] == (0,probe['wanted']['price'],row[4])
            and left[:slot]+left[slot+1:] == right[:slot]+right[slot+1:]
            and after[:3] == (before[0],before[1],probe['gold']) and before[3:22] == after[3:22]
            and store.stock.relics(before) == store.stock.relics(after)
            and store.stock.deck(after) == store.stock.deck(before)+((int(row[1]),0),))


def consume(env, row, slot, info):
    kernel().consume(env, info['step'], slot, int(row[1])-1, int(row[3]), *info['words'], info['audible'])


def install(engine):
    if getattr(engine,'_colorless_courier_installed',False):
        return engine
    source, inner = engine._source, engine._inner
    tracker = engine._courier_reward_process
    show, prior = inner._shelf, inner.step

    def shelf():
        frame = show()
        if frame.page != 'SHOP_SCREEN' or frame.action_gaps != (store.stock.GAP,):
            return frame
        v = inner._parent.state.vector
        raw = source._current
        if (green.COURIER not in dict(store.stock.relics(v)) or raw.engine_steps != frame.engine_steps
                or source._env.steps != frame.engine_steps or raw.packet_sha256 != raw.choice_metadata['packet_sha256']):
            return frame
        rows = store.shop_rows(v)
        rights = store.rights(v,rows)
        if rights is None:
            return frame
        bindings = {(b.choice_row,b.simulator_id) for b in raw.bindings if b.operation=='shop_internal_slot'}
        for j,(slot,row) in enumerate(rows):
            aid, physical = 110+j,81+slot
            if slot not in (5,6) or aid in inner._commands or not row[5] or (slot,physical) not in bindings or not raw.backend_mask[physical]:
                continue
            receipt = raw.choice_metadata['choices'][slot]
            if not (receipt['legal'] and receipt['described'] and receipt['slot']==slot and receipt['sim_action']==physical
                    and receipt['source_ref']['container']=='displayed_shop_slots' and row[:5]==(receipt['kind'],*receipt['parameters'])):
                continue
            info = expected(source,v,slot,tracker)
            if info:
                clone = source._env.clone()
                consume(clone,row,slot,info)
                if clone.is_valid(physical) and clone.step(physical) and matches(source._backend,v,tuple(clone.observe()),slot,info,clone):
                    inner._commands[aid]=(OP,slot)
        mask=tuple(i in inner._commands for i in range(len(frame.supported_actions)))
        complete=rights==set(inner._commands)
        inner._current=replace(frame,supported_actions=mask,policy_mask=mask if complete else None,
                               action_gaps=() if complete else frame.action_gaps)
        return inner._current

    def step(action, *, frame_id, action_version):
        with inner._lock:
            op=inner._commands.get(action) if isinstance(action,Integral) and not isinstance(action,bool) else None
            if not isinstance(op,tuple) or op[0]!=OP:
                return prior(action,frame_id=frame_id,action_version=action_version)
            frame=inner._current
            if frame is None or frame.frame_id!=frame_id or inner._parent is not inner.delegate._current:
                raise StaleFrameError('Colorless stock has changed')
            store.check(action_version==POLICY_VERSION,'Unexpected shop action version')
            inner.delegate._provider.peek()
            slot=op[1]
            v=inner._parent.state.vector
            row=store.row_at(v,slot)
            probe=expected(source,v,slot,tracker)
            store.check(probe and source._env.is_valid(81+slot),'Expired colorless card or price')
            consume(source._env,row,slot,probe)
            after=inner._execute(slot)
            store.check(after.engine_steps==frame.engine_steps+1 and matches(source._backend,v,after.state.vector,slot,probe,source._env),
                        'Physical colorless purchase differs from original rules')
            tracker.record.setdefault('colorless_purchases',[]).append(dict(step=frame.engine_steps,physical_slot=slot,
                before_words=list(probe['words']),after_words=list(probe['math'][1:]),audible=probe['audible'],
                bought=probe['face'],paid=int(row[3]),replacement=probe['wanted']['name'],
                next_price=probe['wanted']['price'],after_gold=probe['gold']))
            tracker.aligned=None
            return inner._shelf()

    inner._shelf,inner.step=shelf,step
    engine._colorless_courier_installed=True
    return engine


def project(frame,engine):
    return frame
