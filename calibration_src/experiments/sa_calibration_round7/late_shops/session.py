"""Sell original no-equip-effect relics only after a physical price and inventory receipt."""
import json
from pathlib import Path
from dataclasses import replace
from numbers import Integral
from experiments.public_shop.session import check,row_at,shop_rows
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError
from ..shop_range import session as stock

RULES=json.loads(Path(__file__).with_name('PERMISSIONS.json').read_text())
PASSIVE=frozenset(RULES['eligible'].values())
PAYMENT=frozenset(RULES['ordinary_payment'].values())
OP='r7_ordinary_relic_purchase'

def settlement(before,after,slot):
    row=row_at(before,slot)
    face=int(row[1]);price=int(row[3]);held=stock.relics(before)
    if not (row[0]==2 and face in PASSIVE and face not in dict(held) and len(held)<40 and set(dict(held))<=PAYMENT and 0<price<=before[2]):
        return False
    shelves=stock.stock(before)
    return (after[:2]==before[:2] and after[2]==before[2]-price and after[3:23]==before[3:23]
            and stock.relics(after)==held+((face,0),) and stock.deck(after)==stock.deck(before)
            and stock.stock(after)==shelves[:slot]+((0,)*5,)+shelves[slot+1:])

def rights(vector,rows):
    result={178}|{110+i for i,(_,row) in enumerate(rows) if row[5]}
    for i,potion in enumerate(vector[17:17+int(vector[16])]):
        if potion:
            if potion not in stock.POTION_IDS:return None
            result.add(105+i)
            if potion in stock.OUTSIDE:result.add(70+i)
    return result

def install(engine):
    inner=engine._inner;source=inner._core._session
    shelf,previous=inner._shelf,inner.step
    def show():
        f=shelf();raw=source._current;v=inner._parent.state.vector
        if (f.done or f.page!='SHOP_SCREEN' or stock.GAP not in f.action_gaps or set(f.action_gaps)!={stock.GAP}
            or v[5:10]!=(20,8,0,1,0) or not 1<=v[16]<=5 or source._env.steps!=f.engine_steps
            or raw.engine_steps!=f.engine_steps or raw.packet_sha256!=raw.choice_metadata.get('packet_sha256')):return f
        rows=shop_rows(v);commands=inner._commands
        supported=rights(v,rows)
        if supported is None:return f
        physical={(b.choice_row,b.simulator_id) for b in raw.bindings if b.operation=='shop_internal_slot'}
        new=False
        for j,(slot,row) in enumerate(rows):
            aid=110+j;eid=81+slot
            if aid in commands or not row[5] or row[0]!=2 or int(row[1]) not in PASSIVE:continue
            d=raw.choice_metadata['choices'][slot]
            if (d['slot']!=slot or d['sim_action']!=eid or not d['described'] or not d['legal']
                or (slot,eid) not in physical or not raw.backend_mask[eid] or d['source_ref']['container']!='displayed_shop_slots'
                or row[:5]!=(d['kind'],*d['parameters'])):continue
            trial=source._env.clone()
            if trial.is_valid(eid) and trial.step(eid) and settlement(v,tuple(trial.observe()),slot):
                commands[aid]=(OP,slot);new=True
        if not new:return f
        mask=tuple(i in commands for i in range(len(f.supported_actions)))
        complete=set(commands)==supported
        inner._current=replace(f,supported_actions=mask,policy_mask=mask if complete else None,action_gaps=() if complete else f.action_gaps)
        return inner._current
    def step(a,*,frame_id,action_version):
        with inner._lock:
            op=inner._commands.get(a) if isinstance(a,Integral) and not isinstance(a,bool) else None
            if not isinstance(op,tuple) or op[0]!=OP:return previous(a,frame_id=frame_id,action_version=action_version)
            f=inner._current
            if f is None or f.frame_id!=frame_id or inner.delegate._current is not inner._parent:
                raise StaleFrameError('The quoted store inventory changed')
            check(action_version==POLICY_VERSION,'The store action version has changed')
            inner.delegate._provider.peek();slot=op[1];before=inner._parent.state.vector
            after=inner._execute(slot)
            check(after.engine_steps==f.engine_steps+1 and settlement(before,after.state.vector,slot),'Sold relic or price changed')
            return inner._shelf()
    inner._shelf=show;inner.step=step
    return engine
project=stock.project
