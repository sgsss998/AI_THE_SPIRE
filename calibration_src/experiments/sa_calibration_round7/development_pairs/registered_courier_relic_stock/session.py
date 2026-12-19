"""Expose a paid Courier relic only after its slot, stock pools, assets and random streams agree."""
from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory

from silent_env.runtime import StaleFrameError
from ..registered_shop_acquisitions import instant
from ..registered_shop_frontiers import positions
from ..registered_shop_frontiers.session import HELD
from . import rules

HERE=Path(__file__).resolve().parent
store=instant.store
OP='registered_courier_restock_relic'
SUPPORTED=frozenset(map(instant.K,(
    'ANCIENT_TEA_SET','STRANGE_SPOON','MUMMIFIED_HAND','STONE_CALENDAR','PEAR','ICE_CREAM',
    'TWISTED_FUNNEL','TOOLBOX','LANTERN','THE_ABACUS','PEN_NIB','ART_OF_WAR','HAND_DRILL')))
COURIER,PEAR,NIB,MEMBER=map(instant.K,('THE_COURIER','PEAR','PEN_NIB','MEMBERSHIP_CARD'))
EXCLUDED=frozenset(map(instant.K,('OLD_COIN','SMILING_MASK','MAW_BANK','THE_COURIER')))

@lru_cache
def kernel():
    with TemporaryDirectory() as temp:
        return instant.build(temp,HERE/'purchase.cpp','_r7_courier_stock_receipt')

def expected(engine,v,slot):
    row=store.row_at(v,slot)
    item=int(row[1])
    held=store.stock.relics(v)
    ids=set(dict(held))
    if (item not in SUPPORTED or row[0]!=2 or item in ids or not 0<row[3]<=v[2] or len(held)>=40
            or COURIER not in ids or not ids<=HELD|SUPPORTED|{MEMBER}):
        return None
    env=engine._source._env
    words,pitch=engine._courier_reward_process.state(env)
    streams=instant.supplies.reader().snapshot(env)
    if words is None or tuple(streams['math'][1:])!=tuple(words):return None
    source=positions.observer().snapshot(env)
    quote=rules.draw(source,source['merchant'],MEMBER in ids,EXCLUDED)
    if quote is None or quote['skipped']:return None
    next_id=quote['name']
    stock=list(store.stock.stock(v))
    stock[slot]=(2,next_id,0,quote['price'],row[4])
    a,b,n=quote['merchant']
    out=dict(streams,merchant=(n,a,b))
    gain=10 if item==PEAR else 0
    ma,mb,draws=rules.presentation(words,pitch,item==PEAR)
    out['math']=(streams['math'][0]+draws,ma,mb)
    return dict(step=env.steps,slot=slot,item=item,price=int(row[3]),words=tuple(words),pitch=pitch,
                streams=out,pools=quote['pools'],stock=tuple(stock),held=held+((item,int(item==NIB)),),
                hp=int(v[0])+gain,max_hp=int(v[1])+gain,gold=int(v[2]-row[3]),replacement=next_id,
                next_price=quote['price'],draws=draws)

def consume(env,proof):
    kernel().pay(env,proof['step'],proof['slot'],proof['item']-1,proof['price'],
                 *proof['words'],proof['pitch'])

def matches(env,before,after,p):
    if (after[:3]!=(p['hp'],p['max_hp'],p['gold']) or after[3:23]!=before[3:23]
            or store.stock.relics(after)!=p['held'] or store.stock.stock(after)!=p['stock']
            or store.stock.deck(before)!=store.stock.deck(after) or instant.payment.bank(env)
            or instant.supplies.reader().snapshot(env)!=p['streams']):
        return False
    shelf=positions.observer().snapshot(env)
    return all(shelf[k]==p['pools'][k] for k in rules.KEPT)

def install(engine):
    if getattr(engine,'_registered_courier_relic_stock',False):return engine
    inner,src=engine._inner,engine._source
    previous_shelf,previous_step=inner._shelf,inner.step
    def shelf():
        f=previous_shelf()
        if f.page!='SHOP_SCREEN' or f.action_gaps!=(store.stock.GAP,):return f
        v=inner._parent.state.vector
        raw=src._current
        if (v[5:10]!=(20,8,0,1,0) or COURIER not in dict(store.stock.relics(v))
                or raw.engine_steps!=f.engine_steps or src._env.steps!=f.engine_steps
                or raw.packet_sha256!=raw.choice_metadata['packet_sha256']):return f
        rows=store.shop_rows(v)
        rights=store.rights(v,rows)
        if rights is None:return f
        bindings={(b.choice_row,b.simulator_id) for b in raw.bindings if b.operation=='shop_internal_slot'}
        for j,(slot,row) in enumerate(rows):
            aid,eid=110+j,81+slot
            if slot not in (7,8,9) or aid in inner._commands or not row[5] or (slot,eid) not in bindings or not raw.backend_mask[eid]:continue
            entry=raw.choice_metadata['choices'][slot]
            if not (entry['legal'] and entry['described'] and entry['slot']==slot and entry['sim_action']==eid
                    and entry['source_ref']['container']=='displayed_shop_slots' and row[:5]==(entry['kind'],*entry['parameters'])):continue
            p=expected(engine,v,slot)
            if p is None:continue
            clone=src._env.clone()
            consume(clone,p)
            if clone.is_valid(eid) and clone.step(eid) and matches(clone,v,tuple(clone.observe()),p):
                inner._commands[aid]=(OP,slot)
        mask=tuple(i in inner._commands for i in range(len(f.supported_actions)))
        complete=rights==set(inner._commands)
        inner._current=replace(f,supported_actions=mask,policy_mask=mask if complete else None,action_gaps=() if complete else f.action_gaps)
        return inner._current
    def step(action,*,frame_id,action_version):
        with inner._lock:
            op=inner._commands.get(action) if isinstance(action,Integral) and not isinstance(action,bool) else None
            if not isinstance(op,tuple) or op[0]!=OP:
                return previous_step(action,frame_id=frame_id,action_version=action_version)
            f=inner._current
            if f is None or f.frame_id!=frame_id or inner.delegate._current is not inner._parent:
                raise StaleFrameError('The quoted Courier stock has changed')
            store.check(action_version==instant.POLICY_VERSION,'Shop action version changed')
            inner.delegate._provider.peek()
            v=inner._parent.state.vector
            p=expected(engine,v,op[1])
            store.check(p is not None and src._env.is_valid(81+op[1]),'Unverified Courier sale')
            consume(src._env,p)
            after=inner._execute(op[1])
            store.check(after.engine_steps==f.engine_steps+1 and matches(src._env,v,after.state.vector,p),'Courier restock changed')
            engine._courier_reward_process.record.setdefault('courier_relic_sales',[]).append(dict(
                step=f.engine_steps,slot=p['slot'],item=p['item'],paid=p['price'],gold=p['gold'],
                replacement=p['replacement'],next_price=p['next_price'],before_words=list(p['words']),
                after_words=list(p['streams']['math'][1:]),audible=p['pitch'],draws=p['draws']))
            engine._courier_reward_process.aligned=None
            return inner._shelf()
    inner._shelf,inner.step=shelf,step
    engine._registered_courier_relic_stock=True
    return engine

def project(frame,engine):
    return frame
