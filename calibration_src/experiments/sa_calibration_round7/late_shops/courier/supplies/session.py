"""Bind Courier potion replacement and price to the original physical shelf and both RNG streams."""
from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ....death_family.thief_rewards.observation.build import build
from ....shop_range.followup.effects import Sequence,POOL
from ... import session as store
from ...payment import session as payment
from ..prediction.predict import f32

COURIER=store.stock.relic_id('THE_COURIER')
MEMBER=store.stock.relic_id('MEMBERSHIP_CARD')
OP='r7_courier_physical_bottle'
HERE=Path(__file__).resolve().parent
RNG_FILE=HERE.parents[2]/'deep_state/regrow/chest_rng.cpp'

@lru_cache(maxsize=1)
def reader():
    with TemporaryDirectory() as tmp:return build(tmp,RNG_FILE,'_r7_city_chest_rng')

def stream_from(raw):
    calls,a,b=raw
    return Sequence((a,b,calls))

def expected_stock(streams,member):
    potion=stream_from(streams['potion']);merchant=stream_from(streams['merchant'])
    roll=potion.integer(100)
    rarity='COMMON' if roll<65 else 'UNCOMMON' if roll<90 else 'RARE'
    while True:
        next_potion=POOL[potion.integer(len(POOL))]
        if next_potion['rarity']==rarity:break
    unit=f32((merchant.next()>>40)/(1<<24))
    scale=f32(f32(.95)+f32(unit*f32(f32(1.05)-f32(.95))))
    quoted=int(f32(f32(scale*{'COMMON':50,'UNCOMMON':75,'RARE':100}[rarity])+.5))
    quoted=int(f32(f32(quoted*f32(.8))+.5))
    if member:quoted=int(f32(f32(quoted*.5)+.5))
    final=dict(streams)
    for key,stream in [('merchant',merchant),('potion',potion)]:
        a,b,count=stream.state();final[key]=(count,a,b)
    return next_potion['wire'],quoted,final

def receipt(v,w,slot,old,after):
    rack=store.stock.stock(v);row=rack[slot];held=dict(store.stock.relics(v));belt=list(v[17:22])
    if (row[0]!=3 or COURIER not in held or store.stock.SOZU in held or payment.B in held or
        not 0<row[3]<=v[2] or 0 not in belt[:int(v[16])]):return False
    replacement,quoted,end=expected_stock(old,MEMBER in held)
    belt[belt.index(0)]=row[1];wanted=(3,replacement,0,quoted,row[4])
    return (end==after and w[:3]==(v[0],v[1],v[2]-row[3]) and w[3:17]==v[3:17] and w[17:22]==tuple(belt) and
            w[22:26]==v[22:26] and store.stock.relics(w)==store.stock.relics(v) and store.stock.deck(w)==store.stock.deck(v) and
            store.stock.stock(w)==rack[:slot]+(wanted,)+rack[slot+1:])

def install(engine):
    # Payment covers the one-time card removal, cancellation and both kinds of potion refusal.
    # Its existing sold-out test stays closed for actual Courier restocks.
    bind(payment.install,EXTRA=payment.EXTRA|{COURIER},OP='r7_courier_paid_fallback',PURGE='r7_courier_purge',
         CANCEL='r7_courier_cancel',DROP='r7_courier_drop')(engine)
    inner=engine._inner;src=engine._source;shelf,previous=inner._shelf,inner.step
    def render():
        f=shelf();v=inner._parent.state.vector;raw=src._current
        if (f.page!='SHOP_SCREEN' or f.action_gaps!=(store.stock.GAP,) or COURIER not in dict(store.stock.relics(v)) or
            f.engine_steps!=src._env.steps or raw.engine_steps!=f.engine_steps or raw.packet_sha256!=raw.choice_metadata['packet_sha256']):return f
        rows=store.shop_rows(v);rights=store.rights(v,rows)
        if not rights:return f
        physical={(b.choice_row,b.simulator_id) for b in raw.bindings if b.operation=='shop_internal_slot'}
        for j,(slot,offer) in enumerate(rows):
            aid=110+j;eid=81+slot
            if aid in inner._commands or offer[0]!=3 or not offer[5] or not raw.backend_mask[eid] or (slot,eid) not in physical:continue
            d=raw.choice_metadata['choices'][slot]
            if (d['slot']!=slot or d['sim_action']!=eid or not d['described'] or not d['legal'] or
                d['source_ref']['container']!='displayed_shop_slots' or offer[:5]!=(d['kind'],*d['parameters'])):continue
            trial=src._env.clone();streams=reader().snapshot(trial)
            if trial.is_valid(eid) and trial.step(eid) and receipt(v,tuple(trial.observe()),slot,streams,reader().snapshot(trial)):
                inner._commands[aid]=(OP,slot)
        mask=tuple(i in inner._commands for i in range(len(f.supported_actions)))
        complete=rights==set(inner._commands)
        inner._current=replace(f,supported_actions=mask,policy_mask=mask if complete else None,action_gaps=() if complete else f.action_gaps)
        return inner._current
    def step(a,*,frame_id,action_version):
        with inner._lock:
            op=inner._commands.get(a) if isinstance(a,Integral) and not isinstance(a,bool) else None
            if not isinstance(op,tuple) or op[0]!=OP:return previous(a,frame_id=frame_id,action_version=action_version)
            f=inner._current
            if f is None or f.frame_id!=frame_id or inner.delegate._current is not inner._parent:raise StaleFrameError('Potion shelf changed')
            store.check(action_version==POLICY_VERSION,'Unexpected merchant action version');inner.delegate._provider.peek()
            v=inner._parent.state.vector;streams=reader().snapshot(src._env);post=inner._execute(op[1])
            store.check(post.engine_steps==f.engine_steps+1 and receipt(v,post.state.vector,op[1],streams,reader().snapshot(src._env)),'Potion restock disagrees')
            return inner._shelf()
    inner._shelf=render;inner.step=step
    return engine
