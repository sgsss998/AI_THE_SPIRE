"""Expose the original transient exhausted Nightmare cost until its ExhaustCardEffect settles."""
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from numbers import Integral
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from uuid import uuid4
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ...bonfire_offerings import Session
from ...oracles.step_checks import mismatch
from ...selection_inventory import belt
from . import session

TAG='+visible-exhaust-cost-settlement-v1'
START=3323
MARKER=6403
WAIT=223
NIGHTMARE=session.hand.HAND['NIGHTMARE']
FILES=('exhaust.py','exhaust.cpp','timing.py','complete.py','gym_complete.py','../registered_dagger_roster/integration.py',
       '../registered_hand_bottle_rules/bark/receipts.py','../registered_hand_bottle_rules/bark/souls.py')
@lru_cache
def reader():
    with TemporaryDirectory() as tmp:return belt.build(tmp,session.HERE/'exhaust.cpp','_r7_exhaust_card_animation')
def read(v):
    if v[START]!=MARKER:return None
    ident=int(v[START+1])-1
    if (not 0<=ident<=32767 or v[START+2:START+5]!=(NIGHTMARE,0,3) or any(v[START+5:START+106])):
        raise InterfaceMismatch('Unexpected exhaust animation')
    return ident
def trim(f):
    if not f.state.state_version.endswith(TAG) or not f.action_version.endswith(TAG):raise InterfaceMismatch('Unregistered exhaustion timing contract')
    v=f.state.vector;bits=f.supported_actions;policy=f.policy_mask
    if read(v) is not None:
        v=(*v[:START],*(0,)*106,*v[START+106:]);bits=tuple(b and i!=WAIT for i,b in enumerate(bits));policy=bits if policy is not None else None
    return replace(f,state=replace(f.state,vector=v,state_version=f.state.state_version.removesuffix(TAG)),
                   action_version=f.action_version.removesuffix(TAG),supported_actions=bits,policy_mask=policy)

class Public(Session):
    def __init__(self,inner,e):
        super().__init__(inner,e);self.played=None;self.pending=None
    def reset(self,*a,**kw):
        self.played=self.pending=None;return super().reset(*a,**kw)
    def reset_fixture(self,*a,**kw):
        self.played=self.pending=None;return super().reset_fixture(*a,**kw)
    def project(self,f):
        self.inner_frame=f;v=f.state.vector;bits=f.supported_actions;policy=f.policy_mask
        if self.pending is not None:
            if f.done or not v[7] or any(v[START:START+106]) or bits[WAIT]:raise InterfaceMismatch('An active exhaust animation overlaps a public field')
            data=(MARKER,self.pending+1,NIGHTMARE,0,3);v=(*v[:START],*data,*v[START+len(data):])
            bits=tuple(on or j==WAIT for j,on in enumerate(bits));policy=bits if policy is not None else None
        self.public=replace(f,state=replace(f.state,vector=v,state_version=f.state.state_version+TAG),action_version=f.action_version+TAG,
                            supported_actions=bits,policy_mask=policy)
        return self.public
    def real_action_mask(self,*,frame_id):
        if self.public.frame_id!=frame_id:raise StaleFrameError('Expired exhaust timing state')
        return self.public.policy_mask
    def step(self,a,*,frame_id,action_version,**kw):
        with self._lock:
            f=self.public;v=f.state.vector;e=self.engine;env=e._source._env
            if frame_id!=f.frame_id:raise StaleFrameError('Expired exhaust timing state')
            if action_version!=f.action_version:raise InterfaceMismatch('Wrong exhaust timing contract')
            if isinstance(a,bool) or not isinstance(a,Integral) or not 0<=a<len(f.supported_actions) or not f.supported_actions[a]:
                raise UnverifiedSemanticsError('Input is not in the original exhaust timing menu')
            if self.pending is not None:
                # Idle or ending the turn lets the original visual reset the exhausted occurrence.
                if a in (WAIT,170):
                    reader().change(env,f.engine_steps,self.pending,0,3);self.pending=None
                    if a==WAIT:
                        out=self.project(self.inner_frame);self.public=replace(out,frame_id=uuid4().hex);return self.public
            cast=None
            if (f.page=='DELEGATED' and v[5:8]==(20,9,1) and not v[901] and 0<=a<10 and not any(v[START:START+106])
                    and v[1253+6*a]==NIGHTMARE and self.pending is None):
                h,_=session.liquid.single.objects(env)
                if a<len(h) and h[a][2:6]==(0,3,0,0):cast=h[a][1]
            choosing=f.page==session.hand.HAND_PAGE and self.played is not None
            out=self.delegate.step(a,frame_id=self.inner_frame.frame_id,action_version=self.inner_frame.action_version,**kw)
            if cast is not None and out.page==session.hand.HAND_PAGE and e._remaining_menu.task=='NIGHTMARE':self.played=cast
            elif choosing and a==172:
                if (out.page=='DELEGATED' and not out.done and out.state.vector[7] and not out.state.vector[901] and
                        not any(out.state.vector[START:START+106]) and not out.supported_actions[WAIT]):
                    reader().change(env,out.engine_steps,self.played,3,0);self.pending=self.played
                self.played=None
            if out.done or not out.state.vector[7]:self.pending=self.played=None
            return self.project(out)

def wrap(base):
    old=base.interface_signature()
    if old.observation_dimension!=3657 or old.actions!=224 or TAG in old.action_version:raise InterfaceMismatch('Invalid exhaustion timing parent')
    def make_session(engine=None):
        e=base.make_engine() if engine is None else engine
        return Public(base.make_session(e),e)
    @lru_cache
    def signature():
        h=sha256()
        for file in FILES:h.update(file.encode());h.update(sha256((session.HERE/file).read_bytes()).digest())
        pin=lambda previous:sha256(previous.encode()+h.digest()).hexdigest()
        return replace(old,state_version=old.state_version+TAG,state_sha256=pin(old.state_sha256),state_decoder_sha256=pin(old.state_decoder_sha256),
                       action_version=old.action_version+TAG,action_coordinates=old.action_coordinates+TAG,action_adapter_version=old.action_adapter_version+TAG,
                       action_contract_sha256=pin(old.action_contract_sha256),action_source_sha256=pin(old.action_source_sha256))
    def check(f):return base.checks.audit_frame(trim(f))
    def transition(b,a,n):
        if a==WAIT and read(b.state.vector) is not None:
            if read(n.state.vector) is not None or trim(b).state.vector!=trim(n).state.vector or b.engine_steps!=n.engine_steps or b.frame_id==n.frame_id:
                return [mismatch('exhaust_visual_cost_reset','settled same physical occurrence',a)]
            return base.checks.audit_frame(trim(n))
        return base.checks.audit_transition(trim(b),a,trim(n))
    return SimpleNamespace(__name__=base.__name__+'.exhaust',__file__=__file__,parent_edition=base,make_engine=base.make_engine,
        make_session=make_session,interface_signature=signature,checks=SimpleNamespace(audit_frame=check,audit_transition=transition))
