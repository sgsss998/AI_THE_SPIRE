"""Bind the twenty distinct cards offered by the original Act II Library event."""
from dataclasses import replace
from numbers import Integral
import json
from pathlib import Path
from uuid import uuid4
from experiments.action193_grid.session import witness
from experiments.common_relic193.rules import relic_id
from experiments.policy_neow_cards.session import require
from experiments.wing_removal_640.session import current_deck
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch
from ...grids.session import EVENT, Picker
from ...shop_orrery.kernel import reader
from ...shop_range.followup.effects import Sequence

HERE=Path(__file__).resolve().parent
POOLS=json.loads((HERE/'SILENT_POOLS.json').read_bytes())
PAGE='R7_LIBRARY_BOOKS'
WITNESSED=frozenset(relic_id(k) for k in ('RING_OF_THE_SNAKE','WING_BOOTS','LANTERN','BUSTED_CROWN','COFFEE_DRIPPER',
    'MEAL_TICKET','PANDORAS_BOX','MERCURY_HOURGLASS','TOY_ORNITHOPTER'))
def expected(start):
    s=Sequence(start[:3]);adjust=start[3];cards=[]
    while len(cards)<20:
        roll=s.integer(100)+adjust
        pool=POOLS['rare' if roll<3 else 'uncommon' if roll<40 else 'common']
        card=pool[s.integer(len(pool))]
        if card not in cards:cards.append(card)
    return tuple(reversed(cards)),(*s.state(),adjust)

def origin(f,raw,action):
    if not f or f.page!='DELEGATED' or action!=110 or f.done or not raw:return False
    v=f.state.vector
    return (v[4:10]==(2,20,1,0,3,EVENT['THE_LIBRARY']) and not any(v[17:22]) and v[22]<96
            and {n for n in v[32:112:2] if n}<=WITNESSED and raw.engine_steps==f.engine_steps and f.supported_actions[110]
            and any((b.policy_id,b.simulator_id,b.operation)==(110,81,'choose_event_option') for b in raw.bindings))
def bind(engine,old,f,prior_stream):
    e=engine._source._env;raw=engine._raw;v=f.state.vector
    if (f.page!='GRID_UNVERIFIED' or raw is not engine._source._current or raw.engine_steps!=f.engine_steps
            or f.engine_steps!=old.engine_steps+1 or v[26:29]!=(6,1,0) or v[:6]!=old.state.vector[:6]
            or v[16:26]!=old.state.vector[16:26] or v[32:322]!=old.state.vector[32:322] or v[706:898]!=old.state.vector[706:898]
            or raw.choice_metadata['packet_sha256']!=raw.packet_sha256 or len(raw.choice_metadata['choices'])!=20):
        return None
    view=witness().describe(e)
    if (not view['active'] or view['steps']!=f.engine_steps or (view['task'],view['required'],view['selected'])!=(6,1,0)
            or len(view['rows'])!=20 or {i for i,on in enumerate(raw.backend_mask) if on}!=set(range(81,101))):
        return None
    names,end=expected(prior_stream)
    if reader().random_state(e)!=end:return None
    cards=[]
    for j,(d,physical,name) in enumerate(zip(raw.choice_metadata['choices'],view['rows'],names,strict=True)):
        off=322+j*6;cid=int(v[off+1]);link=d['source_ref']
        if (not d['described'] or not d['legal'] or (d['slot'],d['sim_action'],d['kind_name'])!=(j,81+j,'CARD')
            or (link['public_slot'],link['container'])!=(j,'gc.info.toSelectCards.public_grid')
            or d['card_identity']['native_id']!=name or engine._source._backend.CARD_IDS[cid-1]!=name
            or tuple(d['parameters'][:2])!=(cid,0) or v[off:off+6]!=(1,cid,0,0,0,1) or tuple(physical)!=(cid-1,False,-1)):
            return None
        cards.append(cid)
    return tuple(cards)

class Library:
    def advance(self,previous,action,*,frame_id,action_version):
        with self._lock:
            f=self._current
            if f and f.page==PAGE:
                offer,base,raw,book_ids,before_deck=self._library
                if frame_id!=f.frame_id or raw is not self._source._current or raw is not self._raw or self._source._env.steps!=f.engine_steps:
                    raise StaleFrameError('Library offer has expired')
                if action_version!=f.action_version:raise InterfaceMismatch('Library actions changed')
                if not isinstance(action,Integral) or isinstance(action,bool) or not 110<=action<130:raise UnverifiedSemanticsError('Choose one displayed book')
                j=int(action)-110; physical=81+j
                require(current_deck(self)==before_deck and self._source._env.is_valid(physical),'Selected book is no longer available')
                self._current=None
                require(self._source._env.step(physical) and self._source._env.steps==raw.engine_steps+1,'Library card was not taken exactly once')
                final,mapped=self._refresh(raw,physical);w=mapped.state.vector
                require(mapped.page=='DELEGATED' and w[6]==5 and w[:6]==base.state.vector[:6] and w[16:22]==base.state.vector[16:22]
                    and w[32:112]==base.state.vector[32:112] and w[22]==len(before_deck)+1
                    and current_deck(self)==before_deck+((book_ids[j],0,0,False),),'Library card or position changed at receipt')
                p=self._r7_picker=Picker(6,'THE_LIBRARY',offer,base,raw,before_deck,(),(),mapped=mapped,final_raw=final)
                self._library=None
                return self._r7_grid_result(p)
            hit=(self._raw is self._source._current and origin(f,self._raw,action))
            before=reader().random_state(self._source._env) if hit else None
            result=previous(action,frame_id=frame_id,action_version=action_version)
            if not hit:return result
            ids=bind(self,f,result,before)
            if not ids:return result
            self._library=(f,result,self._raw,ids,current_deck(self))
            mask=tuple(i in range(110,130) for i in range(len(result.supported_actions)))
            values=list(result.state.vector)
            values[9]=EVENT['THE_LIBRARY']
            self._current=replace(result,frame_id=str(uuid4()),page=PAGE,state=replace(result.state,vector=tuple(values)),
                                  supported_actions=mask,policy_mask=mask,action_gaps=())
            return self._current
def install(e):
    previous=e.step
    def advance(action,*,frame_id,action_version):
        return Library.advance(e,previous,action,frame_id=frame_id,action_version=action_version)
    e.step=advance
    return e
