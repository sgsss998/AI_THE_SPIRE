"""Ordinary shop row permissions and original-price purchases with observed settlement."""
from dataclasses import replace
from numbers import Integral

from experiments.public_shop.session import check, row_at, shop_rows
from experiments.reward_mask_parity193.session import OUTSIDE, POTION_IDS, POTIONS
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError
from ..event_results.session import PASSIVE, deck, relic_id, relics
from ..shop.session import SPECIAL
from ..smith.session import SmithRoom

PASSIVE_SALES = {relic_id(name): 0 for name in (
    'HAND_DRILL','CLOCKWORK_SOUVENIR','PRESERVED_INSECT','BAG_OF_MARBLES','CHEMICAL_X',
    'SNECKO_SKULL','STRANGE_SPOON','FROZEN_EYE','JUZU_BRACELET','SHURIKEN','ORANGE_PELLETS',
    'AKABEKO','SLING_OF_COURAGE','TOY_ORNITHOPTER','TOOLBOX','LANTERN','ANCHOR','UNCEASING_TOP',
    'SHOVEL','BRONZE_SCALES','ORICHALCUM','ODDLY_SMOOTH_STONE')}
assert PASSIVE_SALES.keys() <= PASSIVE.keys()
BELT,WAFFLE,ABACUS=(relic_id(n) for n in ('POTION_BELT','LEES_WAFFLE','THE_ABACUS'))
COUNTERS = PASSIVE_SALES | {BELT:0,WAFFLE:0,ABACUS:0} | {relic_id(k):1 for k in ('INK_BOTTLE','HAPPY_FLOWER','SUNDIAL')}
SOZU,TOY,BARK=(relic_id(n) for n in ('SOZU','TOY_ORNITHOPTER','SACRED_BARK'))
HEAL_MODS={relic_id(k) for k in ('MARK_OF_THE_BLOOM','MAGIC_FLOWER','BLOODY_IDOL')}
FRUIT,BLOOD=(POTIONS[k]+1 for k in ('FRUIT_JUICE','BLOOD_POTION'))
GAP='shop_potions_relics_cancel_and_full_native_mask_unverified'

def stock(v):
    return tuple(row_at(v,i)[:5] for i in range(15))

def bought(before,after,slot):
    old,new=stock(before),stock(after)
    row=old[slot];rid=int(row[1]);held=dict(relics(before))
    if rid not in COUNTERS or rid in held or len(held)>=40:return False
    hp,mx,gold=before[:3]
    if rid==WAFFLE:hp=mx=mx+7
    expected=old[:slot]+((0,)*5,)+old[slot+1:]
    return (after[:3]==(hp,mx,gold-row[3]) and after[3:16]==before[3:16]
            and after[16]==before[16]+2*int(rid==BELT) and after[16]<=5 and after[17:23]==before[17:23]
            and relics(after)==relics(before)+((rid,COUNTERS[rid]),)
            and deck(before)==deck(after) and expected==new)

def drank(before,after,slot):
    held=dict(relics(before));potion=before[17+slot]
    hp,cap=before[:2];scale=2 if BARK in held else 1
    if potion==FRUIT:cap+=5*scale;hp+=5*scale
    elif potion==BLOOD:hp+=int(cap*(20*scale)/100)
    else:return False
    if TOY in held:hp+=5
    belt=list(before[17:22]);belt[slot]=0
    return (after[:2]==(min(hp,cap),cap) and after[2:17]==before[2:17] and list(after[17:22])==belt
            and before[22:26]==after[22:26] and relics(before)==relics(after) and deck(before)==deck(after)
            and stock(before)==stock(after))

def install(engine):
    inner=engine._inner
    check(isinstance(inner,SmithRoom) and inner._current is None and not getattr(inner,'_r7_store_range',False),'Expected an unused shop')
    door,shelf,old_step=inner._door,inner._shelf,inner.step
    source=inner._core._session
    def render(f):
        raw=source._current;v=inner._parent.state.vector;cust=inner._commands
        if (f.done or v[5:10]!=(20,8,0,1,0) or not 1<=v[16]<=5 or not 0<v[22]<=60
            or raw.engine_steps!=inner._parent.engine_steps or raw.packet_sha256!=raw.choice_metadata.get('packet_sha256')
            or source._env.steps!=raw.engine_steps or set(f.action_gaps)-{GAP}):return f
        held=dict(relics(v));rights={178} if f.page=='SHOP_SCREEN' else {110,171}
        for slot,potion in enumerate(v[17:17+int(v[16])]):
            if not potion:continue
            if potion not in POTION_IDS:return f
            rights.add(105+slot)
            if potion not in OUTSIDE:continue
            aid,eid=70+slot,50+5*slot
            rights.add(aid)
            if (potion not in (FRUIT,BLOOD) or set(held)&HEAL_MODS or not raw.backend_mask[eid]
                or not any((a.policy_id,a.simulator_id)==(aid,eid) for a in raw.bindings)):continue
            trial=source._env.clone()
            if trial.is_valid(eid) and trial.step(eid) and drank(v,tuple(trial.observe()),slot):
                cust[aid]=('r7_drink',slot)
        if f.page=='SHOP_SCREEN':
            physical={(a.choice_row,a.simulator_id) for a in raw.bindings if a.operation=='shop_internal_slot'}
            for j,(slot,row) in enumerate(shop_rows(v)):
                if not row[5]:continue
                aid=110+j;rights.add(aid)
                if aid in cust:continue
                d=raw.choice_metadata['choices'][slot]
                if (d['slot']!=slot or d['sim_action']!=81+slot or not d['described']
                    or d['source_ref']['container']!='displayed_shop_slots' or row[:4]!=(d['kind'],*d['parameters'][:3])):continue
                if row[0]==3 and SOZU in held:
                    cust[aid]=('r7_sozu',slot)
                elif (row[0]==2 and row[1] in COUNTERS and row[1] not in held and not set(held)&(SPECIAL|HEAL_MODS)
                    and (slot,81+slot) in physical and d['legal'] and raw.backend_mask[81+slot]):
                    trial=source._env.clone()
                    if trial.is_valid(81+slot) and trial.step(81+slot) and bought(v,tuple(trial.observe()),slot):
                        cust[aid]=('r7_relic',slot)
        buttons=tuple(i in cust for i in range(len(f.supported_actions)))
        complete=set(cust)==rights
        inner._current=replace(f,supported_actions=buttons,policy_mask=buttons if complete else None,
            action_gaps=() if complete else (GAP,))
        return inner._current
    inner._door=lambda:render(door())
    inner._shelf=lambda:render(shelf())
    def request(a,*,frame_id,action_version):
        with inner._lock:
            op=inner._commands.get(a) if isinstance(a,Integral) and not isinstance(a,bool) else None
            if not isinstance(op,tuple) or op[0] not in ('r7_relic','r7_drink','r7_sozu'):
                return old_step(a,frame_id=frame_id,action_version=action_version)
            f=inner._current
            if f is None or f.frame_id!=frame_id or inner.delegate._current is not inner._parent:raise StaleFrameError('The store has changed')
            check(action_version==POLICY_VERSION,'Unexpected shop command version')
            inner.delegate._provider.peek()
            _,slot=op;v=inner._parent.state.vector;page=f.page
            if op[0]=='r7_sozu':
                check(SOZU in dict(relics(v)) and row_at(v,slot)[0]==3,'Shop potion refusal has changed')
            elif op[0]=='r7_relic':
                w=inner._execute(slot).state.vector
                check(bought(v,w,slot) and source._current.engine_steps==f.engine_steps+1,'Purchase changed an unrelated asset or item')
            else:
                old=inner._parent;inner._current=None
                inner._parent=inner.delegate.step(a,frame_id=old.frame_id,action_version=old.action_version)
                check(drank(v,inner._parent.state.vector,slot) and source._current.engine_steps==f.engine_steps+1,'Shop potion changed another item')
            return inner._shelf() if page=='SHOP_SCREEN' else inner._door()
    inner.step=request;inner._r7_store_range=True
    return engine

def project(frame,engine):
    if frame.page not in ('SHOP_ROOM','SHOP_SCREEN'):return frame
    owner=engine._inner._current
    if (owner is not None and frame.page==owner.page and owner.engine_steps==frame.engine_steps and owner.policy_mask is not None
        and not set(frame.action_gaps)-{GAP} and owner.supported_actions==frame.supported_actions[:len(owner.supported_actions)]
        and not any(frame.supported_actions[len(owner.supported_actions):])):
        return replace(frame,policy_mask=frame.supported_actions,action_gaps=())
    return frame
