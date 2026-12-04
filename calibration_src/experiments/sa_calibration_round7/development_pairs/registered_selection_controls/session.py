from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ...bonfire_offerings import Session
from ...bonfire_colorless.mixed_hand import secret_belt as secret
from ...combat_edges.last_stops.choices import session as hand
from ...ordinary_pairs.brew.session import START
from ...selection_inventory import belt
from ...shop_range.audit import POT,REL
from . import liquid

HERE=Path(__file__).resolve().parent
TAG='+original-card-selection-inventory-v1'
GAP=secret.GAP
FIXED={'FAIRY_POTION','BLOCK_POTION','ANCIENT_POTION','FLEX_POTION','LIQUID_BRONZE','DUPLICATION_POTION',
       'STRENGTH_POTION','REGEN_POTION','WEAK_POTION','FEAR_POTION','SWIFT_POTION','EXPLOSIVE_POTION',
       'POWER_POTION','COLORLESS_POTION','SKILL_POTION','BLESSING_OF_THE_FORGE','GAMBLERS_BREW','LIQUID_MEMORIES',
       'FIRE_POTION','ENERGY_POTION'}
TARGETED={'WEAK_POTION','FEAR_POTION','FIRE_POTION'}
RELICS={'RING_OF_THE_SNAKE','SNECKO_EYE','GOLDEN_IDOL','SSSERPENT_HEAD','ECTOPLASM','GREMLIN_VISAGE','MEAL_TICKET','CALIPERS','RUNIC_DOME'}
@lru_cache
def reader():
    with TemporaryDirectory() as tmp:return belt.build(tmp,HERE/'effects.cpp','_r7_card_picker_inventory')
def context(e,f):
    if (f is None or f.done or f.page not in (hand.HAND_PAGE,*secret.GRIDS) or f.state.vector[5:8]!=(20,9,1)
            or f.action_gaps!=(GAP,)):return None
    v=f.state.vector;raw=e._raw
    if (raw is not e._source._current or raw.engine_steps!=f.engine_steps or e._source._env.steps!=f.engine_steps or
            raw.packet_sha256!=raw.choice_metadata['packet_sha256'] or v[16:22]!=raw.raw_base[16:22] or v[16]!=2 or
            not {REL.get(z) for z in v[32:112:2] if z}<=RELICS):return None
    task=raw.choice_metadata['selection']['task_name']
    if f.page==hand.HAND_PAGE:
        m=e._remaining_menu
        if (m is None or m.raw is not raw or m.task not in ('WARCRY','NIGHTMARE','FORETHOUGHT') or m.task!=task or
                m.layout is None or m.objects!=hand.cards(e)):return None
    else:
        saved=getattr(e,'_r7_skill_grid',None)
        if not saved:return None
        old,objects,positions=saved;name,probe=secret.GRIDS[f.page]
        if (old is not raw or name!=task or hand.cards(e)!=objects or tuple(probe().grid(e._source._env,f.engine_steps))!=positions):return None
    rows=[v[i:i+7] for i in range(993,1253,52)]
    if any(row!=raw.raw_base[i:i+7] for row,i in zip(rows,range(993,1253,52))):return None
    living=[j for j,row in enumerate(rows) if row[0] and row[1]>0 and row[4:7]==(0,0,1)]
    items={j:POT.get(k) for j,k in enumerate(v[17:19]) if k}
    if not items or not set(items.values())<=FIXED:return None
    if 'LIQUID_MEMORIES' in items.values():
        played=getattr(e,'_picker_cast_card',None)
        if (task not in ('WARCRY','FORETHOUGHT') or not played or len(items)!=1 or played[0]!=e._remaining_menu.objects[1] or
                played[1][3:6]!=(0,0,0) or not 2<=len(e._remaining_menu.objects[1])<=59):return None
    if 'GAMBLERS_BREW' in items.values() and (task!='WARCRY' or len(e._remaining_menu.layout.remaining)==0):return None
    if 'SWIFT_POTION' in items.values() and f.page in secret.GRIDS:
        _,piles,positions=e._r7_skill_grid
        if len(piles[0])>6 or len(piles[2])<4 or 'SNECKO_EYE' in {REL.get(w) for w in v[32:112:2]}:return None
    controls={}
    for j,name in items.items():
        wire=int(v[17+j]);controls[105+j]=(j,wire,False,-1)
        if name in TARGETED:
            for t in living:controls[75+5*t+j]=(j,wire,True,t)
        elif name!='FAIRY_POTION':
            controls[70+j]=(j,wire,True,-1)
            if name=='EXPLOSIVE_POTION':
                if len(living)!=1:return None
                controls[75+5*living[0]+j]=(j,wire,True,living[0])
    return controls

def install(e):
    previous=e.step
    e._picker_queue_seen=False
    e._picker_cast_card=None
    def advance(a,*,frame_id,action_version):
        with e._lock:
            request=getattr(e,'_registered_picker_potion',None)
            if request is None:
                f=e._current
                new_card=None
                if (f and f.page=='DELEGATED' and not f.done and f.state.vector[7] and isinstance(a,Integral) and not isinstance(a,bool)
                        and 0<=a<10 and liquid.single.POTION in f.state.vector[17:19]):
                    h,d=liquid.single.objects(e._source._env)
                    if a<len(h):new_card=(d,h[a])
                if (f and f.page==hand.HAND_PAGE and a==172 and e._picker_queue_seen and e._picker_cast_card and
                        any(POT.get(k//6)=='LIQUID_MEMORIES' for k in reader().queue(e._source._env) if k)):
                    d,card=e._picker_cast_card;kind=e._remaining_menu.task
                    out=previous(a,frame_id=frame_id,action_version=action_version)
                    e._picker_cast_card=None
                    return liquid.validate(e,out,d,card[1],kind)
                if e._picker_queue_seen and f is not None and f.page in secret.GRIDS:
                    q=[k for k in reader().queue(e._source._env) if k]
                    if q and any(POT.get(k//6) in ('SWIFT_POTION','BLESSING_OF_THE_FORGE') for k in q):
                        return commit_secret(e,f,a,frame_id,action_version,q)
                out=previous(a,frame_id=frame_id,action_version=action_version)
                if new_card and out.page==hand.HAND_PAGE:e._picker_cast_card=new_card
                elif out.page!=hand.HAND_PAGE:e._picker_cast_card=None
                return out
            raw,op,expected=request;f=e._current;env=e._source._env
            if (raw is not e._raw or not f or f.frame_id!=frame_id or f.action_version!=action_version or a!=110 or
                    (context(e,f) or {}).get(op)!=expected):raise StaleFrameError('Changed physical picker or bottle')
            slot,wire,drink,target=expected;objects=hand.cards(e);m=e._remaining_menu if f.page==hand.HAND_PAGE else None
            grid=e._r7_skill_grid if m is None else None
            reader().use(env,raw.engine_steps,int(raw.raw_base[26]),slot,wire,drink,target)
            if drink:e._picker_queue_seen=True
            new,after=e._refresh(raw,50+5*slot+max(0,target) if drink else 75+slot)
            values=list(raw.raw_base);values[17+slot]=0
            if new.raw_base!=tuple(values) or hand.cards(e)!=objects:raise InterfaceMismatch('Bottle moved a card, actor or resource before selection')
            if m:
                m.raw=new;m.base=after;e._remaining_menu=m
                return e._remaining_choice_frame(m)
            _,cards,slots=grid
            if tuple(secret.GRIDS[f.page][1]().grid(env,env.steps))!=slots:raise InterfaceMismatch('Brew changed secret-card identities')
            e._r7_skill_grid=(new,cards,slots)
            out=list(after.state.vector);out[27:29]=[1,0]
            bits=tuple(110<=i<110+len(slots) for i in range(len(after.supported_actions)));gaps=(GAP,) if any(out[17:22]) else ()
            e._current=replace(after,page=f.page,state=replace(after.state,vector=tuple(out)),supported_actions=bits,policy_mask=None if gaps else bits,action_gaps=gaps)
            return e._current
    e.step=advance

def commit_secret(e,f,a,frame_id,action_version,q):
    raw,old,slots=e._r7_skill_grid;env=e._source._env
    if (raw is not e._raw or raw is not e._source._current or f.frame_id!=frame_id or raw.engine_steps!=env.steps
            or hand.cards(e)!=old or tuple(secret.GRIDS[f.page][1]().grid(env,env.steps))!=slots):raise StaleFrameError('Changed draw-pile grid')
    if f.action_version!=action_version:raise InterfaceMismatch('Changed draw-pile action contract')
    if isinstance(a,bool) or not isinstance(a,Integral) or not 110<=a<110+len(slots) or not f.supported_actions[a]:
        raise UnverifiedSemanticsError('Missing original draw-pile card')
    j=a-110;pos=slots[j];chosen=old[2][pos];remaining=old[2][:pos]+old[2][pos+1:]
    e._current=None;e._r7_skill_grid=None
    if not env.is_valid(81+j) or not env.step(81+j) or env.steps!=raw.engine_steps+1:raise InterfaceMismatch('Secret card did not execute')
    _,f=e._refresh(raw,81+j);got,_,draw,*_=hand.cards(e)
    n=sum(3 for k in q if POT.get(k//6)=='SWIFT_POTION')
    expected=old[0]+(chosen,)+tuple(reversed(remaining[-n:]) if n else ())
    if [r[1] for r in got]!=[r[1] for r in expected] or draw!=(remaining[:-n] if n else remaining):
        raise InterfaceMismatch('Selected card or the three subsequently drawn card occurrences changed')
    if all(POT.get(k//6)!='BLESSING_OF_THE_FORGE' for k in q) and got!=expected:
        raise InterfaceMismatch('Swift Potion changed a card attribute')
    return f

class Public(Session):
    def __init__(self,owner,e):
        super().__init__(owner,e);install(e);self.used=False
    def project(self,f):
        e=self.engine;v=f.state.vector;bits=f.supported_actions;gaps=f.action_gaps;policy=f.policy_mask
        self.controls=context(e,f)
        if self.controls:
            bits=tuple(on or i in self.controls for i,on in enumerate(bits));gaps=();policy=bits
        if self.used and not f.done and v[7]:
            data=list(v)
            for j,w in enumerate(reader().queue(e._source._env),START):
                if w:
                    if data[j] not in (0,w):raise InterfaceMismatch('Pending effect slot already belongs to another operation')
                    data[j]=w
            v=tuple(data)
        self.public=replace(f,state=replace(f.state,vector=v,state_version=f.state.state_version+TAG),supported_actions=bits,policy_mask=policy,action_gaps=gaps)
        return self.public
    def real_action_mask(self,*,frame_id):
        if self.public.frame_id!=frame_id:raise StaleFrameError('Expired physical card picker')
        return self.public.policy_mask
    def step(self,a,*,frame_id,action_version,**kw):
        with self._lock:
            if not self.controls or not isinstance(a,Integral) or isinstance(a,bool) or a not in self.controls:
                return super().step(a,frame_id=frame_id,action_version=action_version,**kw)
            if self.public.frame_id!=frame_id:raise StaleFrameError('Expired original picker')
            if self.public.action_version!=action_version:raise UnverifiedSemanticsError('Incorrect action contract for this picker')
            e=self.engine;e._registered_picker_potion=(e._raw,a,self.controls[a]);self.used=True
            try:return super().step(110,frame_id=frame_id,action_version=action_version,**kw)
            finally:e._registered_picker_potion=None
