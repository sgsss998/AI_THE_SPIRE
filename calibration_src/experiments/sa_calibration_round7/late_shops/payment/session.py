"""Check shop payments, bank expiry, purchase rebates and the physical removal service."""
from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from tempfile import TemporaryDirectory
from pathlib import Path
from experiments.hand_binding_v3.model_env import _model_frame
from experiments.wing_removal_640.session import observer
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from silent_env.observation import schema
from silent_env.runtime import StaleFrameError
from silent_env.interface import InterfaceMismatch
from silent_env.canonical_choices import ActionBinding
from silent_env.policy_actions import POLICY_VERSION
from ...relic_switches import session as flags
from ...death_family.thief_rewards.observation.build import build
from .. import session as base
from ..egg_shelves.session import face,EGGS,FISH
from ..price_rules.session import PAID
from ..acquisitions import session as items
B=base.stock.relic_id('MAW_BANK')
EXTRA={B}|PAID
ECTO=base.stock.relic_id('ECTOPLASM');BLOODY=base.stock.relic_id('BLOODY_IDOL')
STOP={schema()['enums']['CardId'][n]+1 for n in ('ASCENDERS_BANE','NECRONOMICURSE','CURSE_OF_THE_BELL')}
OP='r7_observed_shop_spend';PURGE='r7_grounded_purge';CANCEL='r7_store_cancel';DROP='r7_grounded_drop'
item_receipt=bind(items.settled,PAID=EXTRA)
@lru_cache(maxsize=1)
def kernel():
    with TemporaryDirectory() as tmp:return build(tmp,Path(__file__).with_name('purge.cpp'),'_r7_shop_paid_purge')

def bank(env):return int(flags.reader().read(env,env.steps)[5])
def eligible_purge(env,raw):
    positions=kernel().positions(env);deck=observer().deck(env)
    allowed=[i for i,x in enumerate(deck) if x[0] not in STOP and not x[3]]
    actual=[(int(raw[k+1]),int(raw[k+2])) for k in range(322,706,6) if raw[k]==1]
    return tuple(allowed) if positions==allowed and 0<len(positions)<=60 and actual==[tuple(deck[i][:2]) for i in allowed] else None

def goods(v,w,slot):
    row=base.row_at(v,slot);held=set(dict(base.stock.relics(v)));belt=list(v[17:22])
    if not held<=EXTRA:return False
    if row[0]==2:return item_receipt(v,w,slot)
    cards=base.stock.deck(v);rebate=0
    if row[0]==1 and len(cards)<60:
        types={EGGS[r] for r in held&EGGS.keys()};cards=cards+(face(row,types),)
        if FISH in held and ECTO not in held:
            if BLOODY in held:return False
            rebate=9
    elif row[0]==3 and base.stock.SOZU not in held and 0 in belt[:int(v[16])]:
        belt[belt.index(0)]=row[1]
    else:return False
    shelves=base.stock.stock(v)
    return (w[:3]==(v[0],v[1],v[2]-row[3]+rebate) and w[3:17]==v[3:17] and tuple(belt)==w[17:22]
      and base.stock.deck(w)==cards and base.stock.relics(w)==base.stock.relics(v)
      and base.stock.stock(w)==shelves[:slot]+((0,)*5,)+shelves[slot+1:])

def install(engine):
    inner=engine._inner;src=inner._core._session;old_shelf,old_grid,old=inner._shelf,inner._grid,inner.step
    reserved=None
    original_capture=src._capture
    def capture():
        try:return original_capture()
        except InterfaceMismatch as error:
            if reserved is None or str(error)!='Cannot bind shop grid occurrence':raise
            raw=src._current;v=tuple(src._env.observe());physical=eligible_purge(src._env,v)
            if (not physical or raw.done or raw.engine_steps!=src._env.steps or raw.raw_base!=v
                or raw.packet_sha256!=raw.choice_metadata['packet_sha256'] or any(81<=b.simulator_id<=144 for b in raw.bindings)):raise
            rows=raw.choice_metadata['choices']
            if len(rows)!=len(physical):raise
            additions=[]
            for i,d in enumerate(rows):
                eid=81+i;r=v[322+6*i:328+6*i];ref=d['source_ref']
                if (d['slot']!=i or d['sim_action']!=eid or not d['legal'] or not d['described'] or not raw.backend_mask[eid]
                    or d['kind']!=1 or d['parameters']!=r[1:5] or ref['container']!='gc.info.toSelectCards.public_grid'):raise
                additions.append(ActionBinding(110+i,eid,'shop_internal_slot',i))
            src.shop_grid=physical;src._current=replace(raw,bindings=raw.bindings+tuple(additions),gaps=('native_shop_actions_partial',))
            return src._current
    src._capture=capture
    def shelf():
        f=old_shelf();v=inner._parent.state.vector;raw=src._current
        if (f.page!='SHOP_SCREEN' or f.action_gaps!=(base.stock.GAP,) or raw.engine_steps!=f.engine_steps or v[5:10]!=(20,8,0,1,0)
            or raw.packet_sha256!=raw.choice_metadata['packet_sha256']):return f
        held=set(dict(base.stock.relics(v)));rows=base.shop_rows(v);rights=base.rights(v,rows);cmd=inner._commands
        if not rights or not held<=EXTRA:return f
        physical={(b.choice_row,b.simulator_id) for b in raw.bindings if b.operation=='shop_internal_slot'}
        for j,p in enumerate(v[17:17+int(v[16])]):
            if p and 105+j not in cmd and raw.backend_mask[75+j] and any((b.policy_id,b.simulator_id)==(105+j,75+j) for b in raw.bindings):
                cmd[105+j]=(DROP,j)
        for i,(slot,row) in enumerate(rows):
            aid=110+i;eid=81+slot
            if aid in cmd or not row[5] or row[0] not in (1,2,3,11):continue
            d=raw.choice_metadata['choices'][slot]
            if (d['slot']!=slot or d['sim_action']!=eid or not d['described'] or d['source_ref']['container']!='displayed_shop_slots'
                or d['parameters']!=row[1:5] or row[0]!=d['kind']):continue
            if row[0]==3 and (base.stock.SOZU in held or 0 not in v[17:17+int(v[16])]):
                cmd[aid]=('r7_potion_refused',slot);continue
            if not (d['legal'] and (slot,eid) in physical and raw.backend_mask[eid]):continue
            trial=src._env.clone()
            if not trial.is_valid(eid) or not trial.step(eid):continue
            w=tuple(trial.observe())
            if B in held and bank(trial):continue
            if row[0]==11:
                if (w[6]==4 and w[26:29]==(4,1,0) and w[:3]==(v[0],v[1],v[2]-row[3]) and base.stock.deck(w)==base.stock.deck(v)
                    and base.stock.relics(w)==base.stock.relics(v) and v[16:22]==w[16:22] and eligible_purge(trial,w)):
                    cmd[aid]=(PURGE,slot)
            elif goods(v,w,slot):cmd[aid]=(OP,slot)
        mask=tuple(k in cmd for k in range(len(f.supported_actions)));complete=rights==set(cmd)
        inner._current=replace(f,supported_actions=mask,policy_mask=mask if complete else None,action_gaps=() if complete else f.action_gaps)
        return inner._current
    def grid():
        if reserved is None:return old_grid()
        v=inner._parent.state.vector;positions=eligible_purge(src._env,v)
        base.check(positions is not None,'Shop purge lost its physical card positions')
        src.shop_grid=positions
        kernel().bank(src._env,reserved,False)
        f=old_grid();cmd=inner._commands;raw=src._current
        rights=({110+j for j in range(len(positions))} if inner._pending is None else {172})|{173};cmd[173]=(CANCEL,0)
        for j,pot in enumerate(v[17:17+int(v[16])]):
            if not pot:continue
            rights.add(105+j)
            if (raw.backend_mask[75+j] and any((b.policy_id,b.simulator_id)==(105+j,75+j) for b in raw.bindings)):cmd[105+j]=(DROP,j)
            if pot in base.stock.OUTSIDE:rights.add(70+j)
        mask=tuple(k in cmd for k in range(len(f.supported_actions)));complete=rights==set(cmd)
        inner._current=replace(f,supported_actions=mask,policy_mask=mask if complete else None,action_gaps=() if complete else (base.stock.GAP,))
        return inner._current
    def step(a,*,frame_id,action_version):
        nonlocal reserved
        with inner._lock:
            op=inner._commands.get(a) if isinstance(a,Integral) and not isinstance(a,bool) else None
            f=inner._current
            if reserved is not None and op=='confirm' and f is not None and f.frame_id==frame_id and action_version==POLICY_VERSION:
                kernel().bank(src._env,reserved,True)
                try:
                    end=old(a,frame_id=frame_id,action_version=action_version)
                except Exception:
                    now=inner._parent.state.vector
                    if now[6]==4:kernel().bank(src._env,reserved,False)
                    raise
                reserved=None;return end
            if not isinstance(op,tuple) or op[0] not in (OP,PURGE,CANCEL,DROP,'r7_potion_refused'):
                return old(a,frame_id=frame_id,action_version=action_version)
            if f is None or f.frame_id!=frame_id or inner.delegate._current is not inner._parent:raise StaleFrameError('Store action expired')
            base.check(action_version==POLICY_VERSION,'Wrong current store action');inner.delegate._provider.peek()
            v=inner._parent.state.vector;kind,slot=op
            if kind=='r7_potion_refused':
                base.check(base.row_at(v,slot)[0]==3 and (base.stock.SOZU in dict(base.stock.relics(v)) or 0 not in v[17:17+int(v[16])]),'Potion refusal changed')
                return inner._shelf()
            if kind==DROP:
                pre=inner._parent;inner._current=None;inner._parent=inner.delegate.step(105+slot,frame_id=pre.frame_id,action_version=pre.action_version)
                w=inner._parent.state.vector;belt=list(v[17:22]);belt[slot]=0
                base.check(w[:17]==v[:17] and tuple(belt)==w[17:22] and w[22:112]==v[22:112] and w[322:898]==v[322:898],'Discard changed store inventory')
                return inner._grid() if f.page.startswith('SHOP_GRID') else inner._shelf()
            if kind==PURGE:
                reserved=src._env.clone();inner._commands[a]=13
                try:return old(a,frame_id=frame_id,action_version=action_version)
                except Exception:
                    if inner._parent.state.vector[6]!=4:reserved=None
                    raise
            if kind==CANCEL:
                if inner._pending is not None:inner._pending=None;return inner._grid()
                base.check(reserved is not None,'Missing shop ownership');kernel().cancel(src._env,reserved);reserved=None
                inner._core._current=_model_frame(src._capture());inner._parent=inner.delegate._capture(inner._core._current)
                base.check(inner._parent.state.vector[2]==f.state.vector[2],'Purge cancellation lost gold')
                inner._pending=inner._price=None;return inner._shelf()
            post=inner._execute(slot)
            base.check(post.engine_steps==f.engine_steps+1 and goods(v,post.state.vector,slot)
                      and (B not in dict(base.stock.relics(v)) or not bank(src._env)),'Store purchase did not settle')
            return inner._shelf()
    inner._shelf=shelf;inner._grid=grid;inner.step=step;return engine
