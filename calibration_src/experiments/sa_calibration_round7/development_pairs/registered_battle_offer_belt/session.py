"""Retain the first three physical offers across a verified second potion and expose the queued action."""
from dataclasses import dataclass,fields,replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from uuid import uuid4
from . import spores
from tempfile import TemporaryDirectory
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema
from experiments.reward_ui_adapter.model_env import ModelFrame
from ...bonfire_offerings import Session
from ...nested_offers import session as old
from ...death_family import session as family
from ..registered_permanent_picker_belt import memory
from ..registered_selection_controls.session import START
HERE=Path(__file__).resolve().parent
TAG='+ordered-combat-card-offer-belt-v1'
FOR={'ATTACK_POTION':{'FAIRY_POTION','COLORLESS_POTION'},'SKILL_POTION':{'COLORLESS_POTION'},'POWER_POTION':{'GAMBLERS_BREW'}}
KINDS={'ATTACK_POTION':'ATTACK','SKILL_POTION':'SKILL','POWER_POTION':'POWER','COLORLESS_POTION':'COLORLESS'}
ACTORS={schema()['enums']['MonsterId'][n]+1 for n in ('SPIKE_SLIME_S','ACID_SLIME_S','SPIKE_SLIME_M','FUNGI_BEAST')}
GAP='combat_offer_inventory_actions_unverified'
@lru_cache
def kernel():
    with TemporaryDirectory() as tmp:return old.belt.build(tmp,HERE/'queue.cpp','_r7_battle_offer_queue')

def faces(e,f,kind):
    raw=e._raw
    if raw is None or raw is not e._source._current or not f or f.done or f.page!='DELEGATED' or f.engine_steps!=raw.engine_steps or raw.packet_sha256!=raw.choice_metadata['packet_sha256']:return None
    sel=raw.choice_metadata['selection'];rows=raw.choice_metadata['choices'];skip=kind!='COLORLESS';n=3+int(skip)
    if (sel['task_name']!='DISCOVERY' or not sel['combat_select_active'] or sel['multi_task'] or sel['input_state']!=2 or sel['pick_count']!=1 or len(rows)!=n):return None
    expected=[(110+i,81+i,'select_offered_card') for i in range(3)]+([(177,84,'skip_offers')] if skip else [])
    if [(b.policy_id,b.simulator_id,b.operation) for b in raw.bindings]!=expected or [i for i,x in enumerate(raw.backend_mask) if x]!=list(range(81,81+n)):return None
    out=[]
    for i,r in enumerate(rows):
        ref=r['source_ref'];eid=81+i
        if not r['legal'] or not r['described'] or r['sim_action']!=eid or ref['public_slot']!=i or ref['base_offset']!=322+6*i or not e._source._env.is_valid(eid):return None
        if i==3:
            if r['kind_name']!='SKIP' or ref['container']!='displayed_skip':return None
            continue
        if r['kind_name']!='CARD' or ref['container']!='displayed_card_offers':return None
        card=r['card_identity'];wire=card['observation_id'];native=card['native_id']
        if (wire!=f.state.vector[323+6*i] or e._source._backend.CARD_IDS[wire-1]!=native or
                (native not in old.COLORLESS if kind=='COLORLESS' else schema()['native_card_types'][str(wire-1)]!=kind)):return None
        out.append(native)
    return tuple(out) if len(set(out))==3 else None

@dataclass
class Window:
    raw:object
    kind:str
    offered:tuple
    slot:int
    wire:int
    phase:str
    enemies:tuple
    certified:bool=False
    corpses:tuple=()
    def choices(self):return {110,111,112}|({177} if self.kind!='COLORLESS' else set())
    def bottle(self):
        if self.phase!='open':return set()
        return {105+self.slot}|({70+self.slot} if old.POT[self.wire]!='FAIRY_POTION' else set())

def active(e,f):
    w=getattr(e,'_battle_offer_window',None)
    return w if w and w.raw is e._raw and faces(e,f,w.kind)==w.offered else None

def install(e):
    if getattr(e,'_occupied_offer_installed',False):return e
    e._occupied_offer_installed=True;e._battle_offer_window=None;e._offer_proxy=None;previous=e.step
    def advance(a,*,frame_id,action_version):
        with e._lock:
            f=e._current;raw=e._raw;w=active(e,f);env=e._source._env
            if e._offer_proxy:
                identity,op=e._offer_proxy
                if not w or not w.certified or identity is not raw or a!=110 or f.frame_id!=frame_id or f.action_version!=action_version or op not in w.bottle():raise StaleFrameError('Expired three-card offer')
                drink=op<75;cards=old.effects.extension().cards(env);rng=old.effects.extension().rng(env)
                kernel().take(env,raw.engine_steps,w.slot,w.wire,drink)
                fresh,result=e._refresh(raw,(50+5*w.slot if drink else 75+w.slot))
                expected=list(raw.raw_base);expected[17+w.slot]=0
                if (fresh.raw_base!=tuple(expected) or old.effects.extension().cards(env)!=cards or old.effects.extension().rng(env)!=rng or
                    faces(e,result,w.kind)!=w.offered):raise InterfaceMismatch('The second potion changed cards, combat objects, or random state before selection')
                e._battle_offer_window=replace(w,raw=fresh,phase='queued' if drink else 'discarded')
                return result
            result=previous(a,frame_id=frame_id,action_version=action_version)
            if w:
                if a in w.choices():
                    e._battle_offer_window=None
                    if w.phase=='queued' and old.POT[w.wire]=='COLORLESS_POTION':
                        offered=faces(e,result,'COLORLESS')
                        if not offered or e._raw.raw_base[993:1253]!=w.enemies:raise InterfaceMismatch('The queued colorless potion did not display its own cards')
                        e._battle_offer_window=replace(w,raw=e._raw,kind='COLORLESS',offered=offered,phase='second')
                return result
            if f is None or a not in (70,71):return result
            first=old.POT.get(f.state.vector[17+a-70])
            if first not in FOR or not old.potion_offer(f,a,result,e._raw,e._source._backend):return result
            v=result.state.vector;slots=[j for j,n in enumerate(v[17:19]) if n];enemies=e._raw.raw_base[993:1253]
            actor_rows=[enemies[i:i+52] for i in range(0,260,52) if enemies[i]]
            if (v[16]!=2 or len(slots)!=1 or len(old.effects.extension().cards(env)[0]) not in range(1,9) or
                {old.REL.get(n) for n in v[32:112:2] if n}-{'RING_OF_THE_SNAKE','STRAWBERRY'} or
                not actor_rows or any(r[0] not in ACTORS or r[5] for r in actor_rows) or sum(r[4] and not r[6] for r in actor_rows)!=1 or not kernel().empty(env)):return result
            slot=slots[0];wire=int(v[17+slot]);kind=KINDS[first];offered=faces(e,result,kind)
            if old.POT.get(wire) in FOR[first] and offered:e._battle_offer_window=Window(e._raw,kind,offered,slot,wire,'open',enemies)
            return result
    e.step=advance;return e

def attach(owner,e):
    layer=owner
    while not isinstance(layer,family.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner','_owner') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Missing battle settlement layer')
    pages=layer.pages;previous=pages._publish
    def publish(f):
        result=previous(f);w=active(e,f)
        if not w:return result
        ids={i for i,on in enumerate(result.supported_actions) if on}
        # The physical drink only removed one belt slot and queued one delayed action. A generic death gate can
        # lose the menu while the same previously observed corpse remains visible. Recheck its raw actor rows.
        same_modal_corpse=(w.phase in ('queued','discarded','second') and w.certified and w.corpses and
            result.action_gaps==('death_boundary_unknown',) and e._raw.raw_base[993:1253]==w.enemies and not ids)
        if not same_modal_corpse and (set(result.action_gaps)-{GAP} or ids!=w.choices()):return result
        if w.phase=='open' and not w.certified:
            if result.action_gaps!=(GAP,):return result
            w.certified=True
            w.corpses=tuple((i,tuple(result.state.vector[i:i+52])) for i in range(993,1253,52) if result.state.vector[i] and result.state.vector[i+4] and not result.state.vector[i+6])
        if not w.certified or e._source._env.steps!=f.engine_steps or e._raw.raw_base[993:1253]!=w.enemies:return result
        pages.phase=family.r3.phase.CLEAR
        gaps=(GAP,) if w.phase=='open' else ()
        mask=tuple(j in w.choices() for j in range(len(result.supported_actions)))
        pages._current=replace(result,supported_actions=mask,policy_mask=None if gaps else mask,action_gaps=gaps)
        return pages._current
    pages._publish=publish;return owner

@dataclass(frozen=True)
class Frame(ModelFrame):
    offer_parent:object=None
    buttons:tuple=()
    offer_phase:str=''
    spore_clock:object=None
    changed_fields:tuple=()
    def __getattr__(self,key):
        if key.startswith('_') or key=='offer_parent':raise AttributeError(key)
        return getattr(self.offer_parent,key)

class Public(Session):
    def __init__(self,owner,e):
        self.spore_clock=None
        super().__init__(attach(owner,install(e)),e)
    def reset(self,*args,**kwargs):
        self.spore_clock=None
        return super().reset(*args,**kwargs)
    def reset_fixture(self,*args,**kwargs):
        self.spore_clock=None
        return super().reset_fixture(*args,**kwargs)
    def project(self,f):
        w=active(self.engine,f);base=f.state.vector;v=base;allowed=()
        if w and w.certified and set(f.action_gaps)<={GAP}:
            v=list(base);allowed=tuple(sorted(w.bottle()))
            for start,row in w.corpses:
                if tuple(v[start:start+7])!=row[:7]:raise InterfaceMismatch('Original corpse identity changed during the offer')
                v[start:start+52]=row
            if w.phase=='queued':
                q=kernel().queue(self.engine._source._env)
                if [z for z in q if z]!=[w.wire*6]:raise InterfaceMismatch('The offer lost its pending potion')
                for j,z in enumerate(q,START):
                    if z:
                        if v[j] not in (0,z):raise InterfaceMismatch('Occupied pending effect row')
                        v[j]=z
            rights=tuple(b or i in allowed for i,b in enumerate(f.supported_actions));mask=rights;gaps=()
        else:rights=f.supported_actions;mask=f.policy_mask;gaps=f.action_gaps
        clock=self.spore_clock
        if clock and clock.matches(f) and not gaps and mask==rights:
            if rights[223]:raise InterfaceMismatch('A second physical clock occupies this offer')
            v=spores.project(clock,f,v)
            if not clock.settled and f.state.vector[905]==1:rights=mask=tuple(b or j==223 for j,b in enumerate(rights))
        else:clock=None
        values={k.name:getattr(f,k.name) for k in fields(ModelFrame)}
        values.update(state=replace(f.state,vector=tuple(v),state_version=f.state.state_version+TAG),action_version=f.action_version+TAG,supported_actions=rights,policy_mask=mask,action_gaps=gaps)
        self.public=Frame(**values,offer_parent=f,spore_clock=clock,buttons=allowed,offer_phase=(w.phase if w and w.certified and set(f.action_gaps)<={GAP} else ''),changed_fields=() if v is base else tuple((j,x) for j,x in enumerate(v) if x!=base[j]));return self.public
    def real_action_mask(self,*,frame_id):
        if self.public.frame_id!=frame_id:raise StaleFrameError('Expired offer')
        return self.public.policy_mask
    def step(self,a,*,frame_id,action_version,**kw):
        with self._lock:
            f=self.public
            if frame_id!=f.frame_id:raise StaleFrameError('Expired three-card offer')
            if action_version!=f.action_version:raise InterfaceMismatch('Wrong three-card contract')
            if isinstance(a,bool) or not isinstance(a,Integral) or not 0<=a<len(f.supported_actions) or not f.supported_actions[a]:raise UnverifiedSemanticsError('Unavailable combat offer input')
            if a==223 and f.spore_clock and not f.spore_clock.settled:
                self.spore_clock=replace(f.spore_clock,settled=True)
                self.public=replace(self.project(f.offer_parent),frame_id=uuid4().hex)
                return self.public
            prior=f.offer_parent;e=self.engine
            if a in f.buttons:e._offer_proxy=(e._raw,a)
            try:
                n=self.delegate.step(110 if a in f.buttons else a,frame_id=prior.frame_id,action_version=prior.action_version,**kw)
            finally:e._offer_proxy=None
            if f.spore_clock and (f.offer_phase or active(e,n)) and f.spore_clock.matches(n):self.spore_clock=f.spore_clock
            else:self.spore_clock=spores.observe(e,prior,a,n)
            return self.project(n)
