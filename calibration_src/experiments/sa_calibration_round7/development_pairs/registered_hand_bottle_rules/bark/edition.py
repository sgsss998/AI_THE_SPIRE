"""Expose Sacred Bark's real two-card discard grid and outstanding card-landing events."""
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from numbers import Integral
from types import SimpleNamespace
from uuid import uuid4
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ....bonfire_offerings import Session
from ....selection_inventory import belt
from ....ordinary_pairs.brew.session import START
from ....oracles.step_checks import mismatch
from ..advanced import edition as parent
from . import physical,souls

HERE=souls.HERE
TAG='+double-liquid-original-selection-and-discard-flight-v1'
POTION=physical.single.POTION
BARK=physical.single.BARK
SURVIVOR=physical.single.IDS['CardId']['SURVIVOR']+1
FILES=('edition.py','drink.cpp','physical.py','souls.py','souls.cpp','geometry.py','gym_env.py','receipts.py',
       '../../registered_dagger_roster/integration.py','../../../liquid_memories/single/session.py',
       '../../../liquid_memories/single/physical.cpp','../../../death_family/thief_rewards/observation/build.py')
def available(e,f,spent):
    if spent is None or f.done or f.page!='DELEGATED' or belt.GAP not in f.action_gaps:return None
    r=e._raw;v=f.state.vector
    if (r is None or r is not e._source._current or r.engine_steps!=f.engine_steps or e._source._env.steps!=f.engine_steps or
            r.packet_sha256!=r.choice_metadata['packet_sha256'] or v[5:8]!=(20,9,1) or v[16:22]!=r.raw_base[16:22] or
            {int(k) for k in v[32:112:2] if k}!={BARK} or tuple(x for x in v[17:22] if x)!=(POTION,)):return None
    meta=r.choice_metadata['selection'];o=r.hand_order
    if not o.active or not meta['multi_task'] or meta['task_name']!='DISCARD' or meta['pick_count']!=1 or meta['can_pick_zero']:return None
    count=len(o.remaining)+len(o.selected);slot=v[17:22].index(POTION)
    if {j for j in range(70,110) if f.supported_actions[j]}!={105+slot}:return None
    if not physical.reader().available(e._source._env,f.engine_steps,slot,count):return None
    return slot,count

class Public(Session):
    def __init__(self,delegate,engine):
        super().__init__(delegate,engine)
        self.board=physical.Board(engine)
        self.spent=None;self.drunk=False
    def project(self,f):
        self.lower=f;v=f.state.vector;bits=f.supported_actions;gaps=f.action_gaps;policy=f.policy_mask
        self.offer=available(self.engine,f,self.spent)
        if self.offer is not None:
            slot,_=self.offer;bits=tuple(on or i==70+slot for i,on in enumerate(bits))
            gaps=tuple(g for g in gaps if g!=belt.GAP);policy=None if gaps else bits
        if self.drunk and not f.done and v[7]:
            q=physical.reader().queue(self.engine._source._env)
            if any(q):
                values=list(v)
                for j,w in enumerate(q,START):
                    if w:
                        if values[j]:raise InterfaceMismatch('Two operations occupy the same potion queue slot')
                        values[j]=w
                v=tuple(values)
        if self.board.grid is not None:
            raw,h,p=self.board.grid
            if raw is not self.engine._raw or len(p)<3 or f.page!=physical.single.PAGE:
                raise InterfaceMismatch('Registered discard grid was lost before publication')
            rights=set(range(110,110+len(p)))
            if self.board.pending:rights.add(souls.WAIT)
            bits=tuple(i in rights for i in range(len(bits)))
            gaps=();policy=bits
            v=souls.encode(v,self.board.pending,self.board.first)
        self.public=replace(f,state=replace(f.state,vector=v,state_version=f.state.state_version+TAG),
                  action_version=f.action_version+TAG,supported_actions=bits,action_gaps=gaps,policy_mask=policy)
        return self.public
    def reset(self,*args,**kwargs):
        self.board.clear();self.spent=None;self.drunk=False
        return super().reset(*args,**kwargs)
    def reset_fixture(self,*args,**kwargs):
        self.board.clear();self.spent=None;self.drunk=False
        return super().reset_fixture(*args,**kwargs)
    def real_action_mask(self,*,frame_id):
        if self.public.frame_id!=frame_id:raise StaleFrameError('Expired double discard')
        return self.public.policy_mask
    def step(self,a,*,frame_id,action_version,**kw):
        with self._lock:
            f=self.public;e=self.engine;v=f.state.vector
            if f.frame_id!=frame_id:raise StaleFrameError('Expired double discard')
            if f.action_version!=action_version:raise InterfaceMismatch('Wrong double discard contract')
            if isinstance(a,bool) or not isinstance(a,Integral) or not 0<=a<len(f.supported_actions) or not f.supported_actions[a]:
                raise UnverifiedSemanticsError('Input unavailable on the physical double-card grid')
            base=dict(frame_id=self.lower.frame_id,action_version=self.lower.action_version,**kw)
            if self.board.grid is not None:
                if a==souls.WAIT:self.board.pending=souls.wait_next(self.board.pending)
                elif self.board.first<0:self.board.first=int(a)-110
                elif self.board.first==a-110:self.board.first=-1
                else:
                    g=self.delegate.step(a,**base);self.spent=None;self.drunk=False
                    return self.project(g)
                # Retail changes the selection mark or lets an animation finish. Cards remain in the discard pile.
                out=self.project(self.lower);self.public=replace(out,frame_id=uuid4().hex)
                return self.public
            if self.offer is not None and a==70+self.offer[0]:
                slot,count=self.offer
                out=self.delegate.step(105+slot,**base)
                if out.page!=f.page or out.engine_steps!=f.engine_steps+1 or out.state.vector[17+slot]:raise InterfaceMismatch('Liquid did not clear its slot')
                physical.reader().enqueue(e._source._env,out.engine_steps,slot,count)
                self.drunk=True
                return self.project(out)
            new_spent=None
            if (0<=a<10 and not f.done and f.page=='DELEGATED' and v[5:8]==(20,9,1) and
                    POTION in v[17:22] and BARK in v[32:112:2] and v[905]==1):
                hand,discard=physical.single.objects(e._source._env)
                if a<len(hand) and hand[a][0]==SURVIVOR:new_spent=(hand,discard,hand[a][1],int(a))
            if self.drunk and a==172 and e._raw.hand_order.active:
                layout=e._raw.hand_order
                if len(layout.selected)!=1:raise InterfaceMismatch('Missing selected original discard')
                h,p=physical.single.objects(e._source._env)
                self.board.origin=(p,self.spent,h[layout.selected[0]][1])
            out=self.delegate.step(a,**base)
            if new_spent and not out.done and e._raw.hand_order.active:
                hand,discard,ident,position=new_spent
                post_h,post_d=physical.single.objects(e._source._env)
                if post_h==hand[:position]+hand[position+1:] and post_d==discard:self.spent=ident
            elif self.board.grid is None and (out.done or not out.state.vector[7] or not e._raw.hand_order.active):
                self.spent=None;self.drunk=False;self.board.origin=None
            return self.project(out)

def own_grid(f):
    v=f.state.vector
    if f.page!=physical.single.PAGE or v[905]!=2 or v[27]!=2 or BARK not in v[32:112:2]:return None
    return souls.decode(v)

def clean(f):
    if not f.action_version.endswith(TAG) or not f.state.state_version.endswith(TAG):raise InterfaceMismatch('Unsigned liquid grid')
    v=f.state.vector;masked=f.supported_actions;policy=f.policy_mask
    if own_grid(f) is not None:
        v=(*v[:souls.START],*(0,)*106,*v[souls.START+106:])
        masked=tuple(b and i!=souls.WAIT for i,b in enumerate(masked));policy=masked if policy is not None else None
    return replace(f,state=replace(f.state,vector=v,state_version=f.state.state_version.removesuffix(TAG)),
                   action_version=f.action_version.removesuffix(TAG),supported_actions=masked,policy_mask=policy)

def audit(f,base):
    errors=list(base.checks.audit_frame(clean(f)));v=f.state.vector;meta=own_grid(f)
    if meta is not None:
        pending,selected=meta
        legal=[i for i,on in enumerate(f.supported_actions) if on and i!=souls.WAIT]
        if (f.page!=physical.single.PAGE or legal!=list(range(110,110+len(legal))) or len(legal)<3
                or selected>=len(legal) or bool(pending)!=f.supported_actions[souls.WAIT]):
            errors.append(mismatch('double_liquid_selection','all discard rows, optional single mark, flight wait',meta))
    return errors

def transition(b,a,n,base):
    old=own_grid(b);new=own_grid(n)
    if old is not None and new is not None:
        pending,first=old
        wanted=(souls.wait_next(pending),first) if a==souls.WAIT else (pending,-1 if first==a-110 else a-110)
        errors=list(base.checks.audit_frame(clean(n)))
        if new!=wanted or clean(b).state.vector!=clean(n).state.vector:
            errors.append(mismatch('original_double_liquid_preview',wanted,new))
        return errors
    return list(base.checks.audit_transition(clean(b),a,clean(n)))

def wrap(base):
    old=base.interface_signature()
    if old.observation_dimension!=3657 or old.actions!=224 or TAG in old.action_version:raise InterfaceMismatch('Wrong liquid grid parent')
    def make_session(engine=None):
        e=base.make_engine() if engine is None else engine
        return Public(base.make_session(e),e)
    @lru_cache
    def signature():
        h=sha256()
        for name in FILES:
            h.update(name.encode());h.update(sha256((HERE/name).read_bytes()).digest())
        def pin(s):return sha256(s.encode()+h.digest()).hexdigest()
        return replace(old,state_version=old.state_version+TAG,state_sha256=pin(old.state_sha256),state_decoder_sha256=pin(old.state_decoder_sha256),
                       action_version=old.action_version+TAG,action_coordinates=old.action_coordinates+TAG,
                       action_adapter_version=old.action_adapter_version+TAG,action_contract_sha256=pin(old.action_contract_sha256),
                       action_source_sha256=pin(old.action_source_sha256))
    return SimpleNamespace(__name__=base.__name__+'.bark_grid',__file__=__file__,parent_edition=base,make_engine=base.make_engine,
        make_session=make_session,interface_signature=signature,checks=SimpleNamespace(audit_frame=lambda f:audit(f,base),audit_transition=lambda b,a,n:transition(b,a,n,base)))

runtime=wrap(parent)
parent_edition=runtime.parent_edition
make_engine=runtime.make_engine
make_session=runtime.make_session
interface_signature=runtime.interface_signature
checks=runtime.checks
