"""Settle Sundial, Membership Card and War Paint, including bank status and shop random calls."""
from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError
from ...death_family.thief_rewards.observation.build import build
from ...late_shops.courier.supplies import session as supplies
from ...late_shops import session as store
from ...late_shops.payment import session as payment
from ...late_shops.price_rules import session as discounts
from ...shop_range.followup import effects

HERE=Path(__file__).resolve().parent
K=store.stock.relic_id
SUNDIAL,MEMBER,PAINT=map(K,('SUNDIAL','MEMBERSHIP_CARD','WAR_PAINT'))
ALLOWED={SUNDIAL:{K(n) for n in ('TINY_HOUSE','OLD_COIN','MOLTEN_EGG')},
         MEMBER:{K(n) for n in ('RING_OF_THE_SNAKE','MAW_BANK')},
         PAINT:{K(n) for n in ('RING_OF_THE_SNAKE','MOLTEN_EGG','OLD_COIN','ODD_MUSHROOM','RUNIC_DOME')}}
OP='r7_registered_shop_instant_relic'


@lru_cache
def kernel():
    with TemporaryDirectory() as folder:
        return build(folder,HERE/'instant.cpp','_r7_store_instant_relic_process')


def presentation(words,pitch):
    s=effects.Sequence((*words,0))
    if pitch:s.next()
    s.integer(3);s.integer(5);s.next();s.next()
    return s.state()


def expect(engine,v,slot):
    env=engine._source._env
    r=store.row_at(v,slot)
    item=int(r[1])
    held=store.stock.relics(v)
    if (r[0]!=2 or item not in ALLOWED or not set(dict(held))<=ALLOWED[item] or item in dict(held)
            or len(held)>=40 or not 0<r[3]<=v[2]):
        return None
    words,pitch=engine._courier_reward_process.state(env)
    rng=supplies.reader().snapshot(env)
    if words is None or tuple(rng['math'][1:])!=tuple(words):
        return None
    a,b,calls=presentation(words,pitch)
    streams=dict(rng,math=(rng['math'][0]+calls,a,b))
    deck=store.stock.deck(v)
    if item==PAINT:
        count,first,second=rng['misc']
        deck,final=effects.paint(v,(first,second,count))
        a,b,n=final
        streams['misc']=(n,a,b)
    stock=list(store.stock.stock(v));stock[slot]=(0,)*5
    if item==MEMBER:
        for i,entry in enumerate(stock[:14]):
            if entry[0]:
                stock[i]=(*entry[:3],discounts.half(entry[3]),entry[4])
    return dict(step=env.steps,words=tuple(words),pitch=pitch,streams=streams,stock=tuple(stock),deck=tuple(deck),
                held=held+((item,int(item==SUNDIAL)),),gold=int(v[2]-r[3]))


def matches(before,after,probe,env):
    return (after[:3]==(before[0],before[1],probe['gold']) and before[3:23]==after[3:23] and
            store.stock.stock(after)==probe['stock'] and store.stock.deck(after)==probe['deck'] and
            store.stock.relics(after)==probe['held'] and not payment.bank(env) and
            supplies.reader().snapshot(env)==probe['streams'])


def consume(env,slot,row,probe):
    kernel().consume(env,probe['step'],slot,int(row[1])-1,int(row[3]),*probe['words'],probe['pitch'])


def install(engine):
    if getattr(engine,'_shop_simple_relics_installed',False):return engine
    inner,src=engine._inner,engine._source
    previous_shelf,previous_step=inner._shelf,inner.step
    def shelf():
        f=previous_shelf()
        if f.page!='SHOP_SCREEN' or f.action_gaps!=(store.stock.GAP,):return f
        v=inner._parent.state.vector;raw=src._current
        if raw.engine_steps!=f.engine_steps or src._env.steps!=f.engine_steps or raw.packet_sha256!=raw.choice_metadata['packet_sha256']:return f
        rows=store.shop_rows(v);rights=store.rights(v,rows)
        if rights is None:return f
        bindings={(x.choice_row,x.simulator_id) for x in raw.bindings if x.operation=='shop_internal_slot'}
        for j,(slot,row) in enumerate(rows):
            aid,eid=110+j,81+slot
            if slot not in (7,8,9) or aid in inner._commands or not row[5] or (slot,eid) not in bindings or not raw.backend_mask[eid]:continue
            c=raw.choice_metadata['choices'][slot]
            if not (c['legal'] and c['described'] and c['slot']==slot and c['sim_action']==eid and c['source_ref']['container']=='displayed_shop_slots'
                    and row[:5]==(c['kind'],*c['parameters'])):continue
            info=expect(engine,v,slot)
            if info:
                trial=src._env.clone();consume(trial,slot,row,info)
                if trial.is_valid(eid) and trial.step(eid) and matches(v,tuple(trial.observe()),info,trial):
                    inner._commands[aid]=(OP,slot)
        mask=tuple(i in inner._commands for i in range(len(f.supported_actions)))
        complete=rights==set(inner._commands)
        inner._current=replace(f,supported_actions=mask,policy_mask=mask if complete else None,action_gaps=() if complete else f.action_gaps)
        return inner._current
    def step(action,*,frame_id,action_version):
        with inner._lock:
            op=inner._commands.get(action) if isinstance(action,Integral) and not isinstance(action,bool) else None
            if not isinstance(op,tuple) or op[0]!=OP:return previous_step(action,frame_id=frame_id,action_version=action_version)
            frame=inner._current
            if frame is None or frame.frame_id!=frame_id or inner.delegate._current is not inner._parent:raise StaleFrameError('Shop quote changed')
            store.check(action_version==POLICY_VERSION,'Shop action version differs');inner.delegate._provider.peek()
            v=inner._parent.state.vector;slot=op[1];row=store.row_at(v,slot);info=expect(engine,v,slot)
            store.check(info and src._env.is_valid(81+slot),'Invalid shop purchase')
            consume(src._env,slot,row,info)
            after=inner._execute(slot)
            store.check(after.engine_steps==frame.engine_steps+1 and matches(v,after.state.vector,info,src._env),'Relic payment or settlement differs')
            engine._courier_reward_process.record.setdefault('instant_relic_purchases',[]).append(dict(step=frame.engine_steps,
                physical_slot=slot,item=int(row[1]),paid=int(row[3]),after_gold=info['gold'],before_words=list(info['words']),
                after_words=list(info['streams']['math'][1:]),audible=info['pitch']))
            return inner._shelf()
    inner._shelf,inner.step=shelf,step
    engine._shop_simple_relics_installed=True
    return engine


def project(frame,engine):
    return frame
