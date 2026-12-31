"""Project the original egg-upgraded shop display, then use its price and physical slot at purchase."""
from dataclasses import replace
from numbers import Integral
from experiments.public_shop.session import check,row_at,shop_rows
from silent_env.runtime import StaleFrameError
from silent_env.policy_actions import POLICY_VERSION
from ...event_results.session import TYPES
from .. import session as retail
from ..special_values import session as values
EGGS={retail.stock.relic_id(r):t for r,t in (('TOXIC_EGG','SKILL'),('MOLTEN_EGG','ATTACK'),('FROZEN_EGG','POWER'))}
FISH=retail.stock.relic_id('CERAMIC_FISH')
OP='r7_egg_store_goods'

def face(row,types):
    return int(row[1]),max(int(row[2]),int(TYPES[str(int(row[1])-1)] in types))

def transaction(v,w,slot,types):
    row=row_at(v,slot);shelf=retail.stock.stock(v);cards=retail.stock.deck(v)
    belt=list(v[17:22]);stock=retail.stock
    if row[0]==1 and 0<len(cards)<60:cards=cards+(face(row,types),)
    elif row[0]==3 and stock.SOZU not in dict(stock.relics(v)) and 0 in belt[:int(v[16])]:
        belt[belt.index(0)]=int(row[1])
    else:return False
    return (w[:3]==(v[0],v[1],v[2]-row[3]) and w[3:17]==v[3:17] and tuple(belt)==w[17:22]
            and cards==stock.deck(w) and stock.relics(v)==stock.relics(w)
            and stock.stock(w)==shelf[:slot]+((0,)*5,)+shelf[slot+1:])

def install(engine):
    inner=engine._inner;source=inner._core._session;show,old=inner._shelf,inner.step
    def shelf():
        f=show();v=inner._parent.state.vector;held=set(dict(retail.stock.relics(v)));types={EGGS[r] for r in held & EGGS.keys()}
        if (not types or f.page!='SHOP_SCREEN' or f.done or v[5:10]!=(20,8,0,1,0) or not 1<=v[16]<=5
            or set(f.action_gaps)-{retail.stock.GAP}):return f
        raw=source._current
        if raw.engine_steps!=f.engine_steps or raw.packet_sha256!=raw.choice_metadata.get('packet_sha256'):return f
        rows=shop_rows(v);public=list(f.state.vector);remembered=[];cmd=inner._commands
        rights=retail.rights(v,rows)
        if rights is None:return f
        physical={(b.choice_row,b.simulator_id) for b in raw.bindings if b.operation=='shop_internal_slot'}
        for pos,(slot,row) in enumerate(rows):
            dest=322+pos*6;aid=110+pos;eid=81+slot
            if row[0]==1:
                if public[dest:dest+3]!=list(row[:3]):return f
                public[dest+2]=face(row,types)[1]
            remembered.append(tuple(public[dest:dest+6]))
            if (aid in cmd or not row[5] or row[0] not in (1,3,11) or not held<=values.PAID or FISH in held
                or (slot,eid) not in physical or not raw.backend_mask[eid]):continue
            d=raw.choice_metadata['choices'][slot]
            if (d['slot']!=slot or d['sim_action']!=eid or d['source_ref']['container']!='displayed_shop_slots'
                or not d['described'] or not d['legal'] or row[:5]!=(d['kind'],*d['parameters'])):continue
            trial=source._env.clone()
            if not trial.is_valid(eid) or not trial.step(eid):continue
            w=tuple(trial.observe())
            if row[0]==11:
                if (w[6]==4 and w[26:29]==(4,1,0) and w[:3]==(v[0],v[1],v[2]-row[3])
                    and retail.stock.deck(v)==retail.stock.deck(w) and v[16:22]==w[16:22] and retail.stock.relics(v)==retail.stock.relics(w)):cmd[aid]=13
            elif transaction(v,w,slot,types):cmd[aid]=(OP,slot)
        inner._remembered=tuple(remembered)
        public_mask=tuple(i in cmd for i in range(len(f.supported_actions)))
        complete=set(cmd)==rights
        inner._current=replace(f,state=replace(f.state,vector=tuple(public)),supported_actions=public_mask,
            policy_mask=public_mask if complete else None,action_gaps=() if complete else (retail.stock.GAP,))
        return inner._current
    def step(a,*,frame_id,action_version):
        with inner._lock:
            op=inner._commands.get(a) if isinstance(a,Integral) and not isinstance(a,bool) else None
            if not isinstance(op,tuple) or op[0]!=OP:return old(a,frame_id=frame_id,action_version=action_version)
            f=inner._current
            if f is None or f.frame_id!=frame_id or inner.delegate._current is not inner._parent:raise StaleFrameError('Shop offer has changed')
            check(action_version==POLICY_VERSION,'Wrong shop contract');inner.delegate._provider.peek()
            v=inner._parent.state.vector;types={EGGS[r] for r in dict(retail.stock.relics(v)) if r in EGGS};slot=op[1]
            w=inner._execute(slot)
            check(w.engine_steps==f.engine_steps+1 and transaction(v,w.state.vector,slot,types),'Egg shop receipt differs')
            return inner._shelf()
    inner._shelf=shelf;inner.step=step
    return engine
