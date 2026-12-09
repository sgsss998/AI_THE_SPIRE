"""Bind an original merchant quote, observe its RNG, and deliver its verified reward page."""
from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from tempfile import TemporaryDirectory
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from . import instant

store=instant.store

@lru_cache
def kernel():
    with TemporaryDirectory() as temp:
        return instant.build(temp,instant.HERE/'gift_process.cpp','_r7_gift_payment_random')

def presentation(words,pitch,count):
    seq=instant.effects.Sequence((*map(int,words),0))
    if pitch:seq.next()
    for _ in range(count):seq.next()
    seq.integer(3);seq.integer(5);seq.next();seq.next()
    return seq.state()

def install(engine, *, item, parties, operation, receipt, holder, record_name, contents_key):
    src=engine._source;inner=engine._inner;owner=inner.delegate
    old_shelf,old_capture,old_step=inner._shelf,owner._capture,inner.step
    pending=None
    def pay(env,slot,price,step,words,pitch):
        kernel().pay(env,step,slot,item-1,price,*words,pitch)
    def capture(frame):
        nonlocal pending
        if pending and frame.state.vector[6]==2 and owner._reward is None:
            before,slot,pot_rng,probe=pending
            assert receipt(src._env,before,slot,pot_rng)==probe
            owner._reward=holder(owner._provider,owner._delegate,probe[0])
            pending=None
        return old_capture(frame)
    def shelf():
        f=old_shelf()
        if f.page!='SHOP_SCREEN' or f.action_gaps!=(store.stock.GAP,):return f
        v=inner._parent.state.vector;raw=src._current
        if v[5:10]!=(20,8,0,1,0) or set(dict(store.stock.relics(v))) not in parties or raw.engine_steps!=f.engine_steps or raw.packet_sha256!=raw.choice_metadata['packet_sha256']:return f
        rows=store.shop_rows(v);rights=store.rights(v,rows)
        if not rights:return f
        words,pitch=engine._courier_reward_process.state(src._env)
        if words is None:return f
        for j,(slot,row) in enumerate(rows):
            eid,aid=81+slot,110+j
            if row[:2]!=(2,item) or aid in inner._commands or not row[5] or not raw.backend_mask[eid]:continue
            desc=raw.choice_metadata['choices'][slot]
            if (desc['sim_action']!=eid or not desc['described'] or not desc['legal'] or desc['parameters']!=row[1:5]
                or desc['source_ref']['container']!='displayed_shop_slots' or not any(b.operation=='shop_internal_slot' and (b.choice_row,b.simulator_id)==(slot,eid) for b in raw.bindings)):continue
            trial=src._env.clone();old_rng=instant.supplies.reader().snapshot(trial)
            if tuple(old_rng['math'][1:])!=tuple(words):continue
            pot_rng=instant.effects.reader().streams(trial)[0]
            pay(trial,slot,int(row[3]),f.engine_steps,words,pitch)
            if not trial.is_valid(eid) or not trial.step(eid):continue
            proof=receipt(trial,v,slot,pot_rng)
            a,b,count=presentation(words,pitch,1)
            if not proof or instant.supplies.reader().snapshot(trial)['math']!=(old_rng['math'][0]+count,a,b) or instant.payment.bank(trial):continue
            inner._commands[aid]=(operation,slot,pot_rng,proof,tuple(words),pitch)
        mask=tuple(i in inner._commands for i in range(len(f.supported_actions)))
        complete=rights==set(inner._commands)
        inner._current=replace(f,supported_actions=mask,policy_mask=mask if complete else None,action_gaps=() if complete else f.action_gaps)
        return inner._current
    def step(action,*,frame_id,action_version):
        nonlocal pending
        with inner._lock:
            binding=inner._commands.get(action) if isinstance(action,Integral) and not isinstance(action,bool) else None
            if not isinstance(binding,tuple) or binding[0]!=operation:return old_step(action,frame_id=frame_id,action_version=action_version)
            f=inner._current
            if not f or f.frame_id!=frame_id or owner._current is not inner._parent:raise StaleFrameError('Expired gift price')
            if action_version!=instant.POLICY_VERSION:raise InterfaceMismatch('Unknown shop action coordinates')
            owner._provider.peek()
            _,slot,pot_rng,proof,words,pitch=binding
            v=inner._parent.state.vector;price=int(store.row_at(v,slot)[3])
            pay(src._env,slot,price,f.engine_steps,words,pitch)
            pending=(v,slot,pot_rng,proof)
            try:
                result=inner._execute(slot)
                assert isinstance(owner._reward,holder) and result.page=='COMBAT_REWARD'
                after=instant.supplies.reader().snapshot(src._env)
                a,b,_=presentation(words,pitch,1)
                assert after['math'][1:]==(a,b) and not instant.payment.bank(src._env)
                engine._courier_reward_process.record.setdefault(record_name,[]).append(dict(step=f.engine_steps,physical_slot=slot,
                    paid=price,after_gold=int(v[2]-price),before_words=list(words),after_words=[a,b],audible=pitch,**{contents_key:proof[0]}))
                return inner._sync(result)
            finally:pending=None
    owner._capture,inner._shelf,inner.step=capture,shelf,step
    return engine
