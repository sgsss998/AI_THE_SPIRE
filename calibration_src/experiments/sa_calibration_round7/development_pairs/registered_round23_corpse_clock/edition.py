"""Expose independent discard landing and corpse fading, and preserve already faded thieves at player death."""
from dataclasses import dataclass,fields,replace
from functools import lru_cache
from hashlib import sha256
from numbers import Integral
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch
from experiments.reward_ui_adapter.model_env import ModelFrame
from ...bonfire_offerings import Session
from ...oracles.step_checks import mismatch
from ..registered_turns_and_wheel import edition as base
from ..registered_rewards_and_guardian.composition import compose
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import timers
souls=timers.souls
TAG='+strike-landing-death-timer-and-retired-thieves-v1'
HERE=Path(__file__).resolve().parent
FILES=(HERE/'edition.py',HERE/'timers.py',Path(souls.__file__),Path(timers.piles.__file__))
@dataclass(frozen=True)
class Frame(ModelFrame):
    clock_parent:object=None
    strike_clock:object=None
    faded_terminal:tuple=()
    def __getattr__(self,k):
        if k=='clock_parent' or k.startswith('_'):raise AttributeError(k)
        return getattr(self.clock_parent,k)

def values(parent,mark,terminal):
    v=parent.state.vector;bits=parent.supported_actions;mask=parent.policy_mask
    if terminal:
        if not parent.done or mark:raise InterfaceMismatch('Terminal residue outside a player death')
        v=list(v)
        for k,n in terminal:
            if v[k]!=n:raise InterfaceMismatch('Terminal creature status changed')
            v[k]=0
        return tuple(v),bits,mask
    if not mark:return v,bits,mask
    slot=993+52*mark.slot
    if tuple(v[slot:slot+7])!=mark.head or v[mark.at()] not in (0,mark.stacks) or not timers.complete(parent) or parent.done:raise InterfaceMismatch('Expired corpse identity')
    pending=(mark.card,) if mark.phase=='flight' else ()
    if mark.phase in ('after_card','faded_after_card'):
        if bits[223] or any(v[souls.START:souls.START+106]):raise InterfaceMismatch('Overlapping wait after the fast card')
    elif mark.inherited_flight:
        if souls.decode(v)!=(pending,-1) or bits[223]!=bool(pending):raise InterfaceMismatch('Registered discard landing changed')
    else:
        if bits[223]:raise InterfaceMismatch('An incompatible clock occupied the public wait')
        v=souls.encode(v,pending)
    i=mark.at();v=v[:i]+(0 if mark.phase in ('faded','faded_after_card') else mark.stacks,)+v[i+1:]
    bits=bits[:223]+(mark.phase not in ('faded','faded_after_card'),)+bits[224:]
    return v,bits,bits

class Public(Session):
    def project(self,parent,mark=None,terminal=(),advance=False):
        v,rights,mask=values(parent,mark,terminal);data={f.name:getattr(parent,f.name) for f in fields(ModelFrame)}
        data.update(state=replace(parent.state,vector=v,state_version=parent.state.state_version+TAG),supported_actions=rights,policy_mask=mask,
                    action_version=parent.action_version+TAG,frame_id=uuid4().hex if advance else parent.frame_id)
        self.public=Frame(**data,clock_parent=parent,strike_clock=mark,faded_terminal=terminal);return self.public
    def real_action_mask(self,*,frame_id):
        if self.public.frame_id!=frame_id:raise StaleFrameError('Expired original clock')
        return self.public.policy_mask
    def step(self,a,*,frame_id,action_version,**kw):
        with self._lock:
            before=self.public
            if frame_id!=before.frame_id:raise StaleFrameError('Expired original clock')
            if action_version!=before.action_version:raise InterfaceMismatch('Different actor-clock contract')
            if isinstance(a,bool) or not isinstance(a,Integral) or not 0<=a<len(before.supported_actions) or not before.supported_actions[a]:raise UnverifiedSemanticsError('Unavailable original decision')
            parent=before.clock_parent;mark=before.strike_clock
            if a==223 and mark:
                if mark.phase=='flight':
                    if mark.inherited_flight:parent=self.delegate.step(a,frame_id=parent.frame_id,action_version=parent.action_version,**kw)
                    return self.project(parent,replace(mark,phase='landed'),advance=True)
                if mark.phase in ('landed','after_card'):
                    phase='faded' if mark.phase=='landed' else 'faded_after_card'
                    return self.project(parent,replace(mark,phase=phase),advance=True)
                raise InterfaceMismatch('Clocks already settled')
            src=timers.source(self.engine,parent,a)
            after=self.delegate.step(a,frame_id=parent.frame_id,action_version=parent.action_version,**kw)
            pending=timers.opened(self.engine,parent,a,after,src)
            if not pending and timers.after_fast_card(self.engine,mark,parent,a,after):pending=replace(mark,phase='after_card')
            return self.project(after,pending,timers.terminal(self.engine,before,a,after))

def wrap(parent):
    @lru_cache
    def signature():
        old=parent.interface_signature()
        salt=b''.join(sha256(p.read_bytes()).digest() for p in FILES)
        def pin(v):return sha256(v.encode()+salt).hexdigest()
        return replace(old,state_version=old.state_version+TAG,state_sha256=pin(old.state_sha256),state_decoder_sha256=pin(old.state_decoder_sha256),
            action_version=old.action_version+TAG,action_coordinates=old.action_coordinates+TAG,action_contract_sha256=pin(old.action_contract_sha256),
            action_source_sha256=pin(old.action_source_sha256),action_adapter_version=old.action_adapter_version+TAG)
    def make(e=None):
        e=parent.make_engine() if e is None else e
        return Public(parent.make_session(e),e)
    def frame(f):
        p=f.clock_parent;issues=list(parent.checks.audit_frame(p))
        if (f.state.vector,f.supported_actions,f.policy_mask)!=values(p,f.strike_clock,f.faded_terminal) or p.action_gaps!=f.action_gaps:
            issues.append(mismatch('visible actor and selected clock','bound dead actor and same menu',f.page))
        return issues
    def change(b,a,n):
        m=b.strike_clock
        if a==223 and m and m.phase not in ('faded','faded_after_card'):
            phase={'flight':'landed','landed':'faded','after_card':'faded_after_card'}[m.phase]
            inherited=m.inherited_flight and m.phase=='flight'
            valid=n.strike_clock==replace(m,phase=phase) and b.engine_steps==n.engine_steps and b.frame_id!=n.frame_id
            if not valid or not inherited and n.clock_parent is not b.clock_parent:return [mismatch('wait','only the next original event',a)]
            return parent.checks.audit_transition(b.clock_parent,a,n.clock_parent) if inherited else []
        return parent.checks.audit_transition(b.clock_parent,a,n.clock_parent)
    return SimpleNamespace(__name__=__name__,__file__=__file__,make_engine=parent.make_engine,make_session=make,parent_edition=parent,
            interface_signature=signature,checks=SimpleNamespace(audit_frame=frame,audit_transition=change))
def with_rules(rules,tag,extra_files):
    class Observed(Public):
        project=bind(Public.project,TAG=tag)
        step=bind(Public.step,timers=rules)
    return bind(wrap,TAG=tag,FILES=FILES+tuple(extra_files),Public=Observed)

runtime,geometry,SilentA20=compose(base,(wrap,))
make_engine,make_session,interface_signature,checks=runtime.make_engine,runtime.make_session,runtime.interface_signature,runtime.checks
