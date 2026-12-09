"""An independently signed policy contract for more than seven original snake objects."""
from dataclasses import dataclass, fields, replace
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

from experiments.reward_ui_adapter.model_env import ModelFrame
from silent_env.interface import InterfaceMismatch
from ...bonfire_offerings import Session
from ..registered_unified_candidate import edition as base
from . import session
from .roster import active

TAG='+snake-original-roster-v1'
MARKER=6401
START=3323
HERE=Path(__file__).resolve().parent

@dataclass(frozen=True)
class RosterFrame(ModelFrame):
    snake_roster: object = None
    lower: object = None

def words(number):
    if number<0 or number>0xffffffff:raise ValueError('Unrepresentable native object position')
    return (number & 65535,number>>16)

class Public(Session):
    def __init__(self,owner,engine):
        super().__init__(owner,engine)
        self.layer=session.install(owner,engine)

    def project(self,f):
        book=self.layer.roster
        v=f.state.vector
        if active(book):
            reserved=v[START:START+106]
            if any(reserved):raise InterfaceMismatch('Expected two unoccupied extended monster rows')
            suffix=tuple(n for x in (len(book.bodies),*(p+1 for p in book.positions())) for n in words(x))
            meta=(MARKER,*suffix)
            v=(*v[:START],*meta,*v[START+len(meta):])
        state=replace(f.state,vector=v,state_version=f.state.state_version+TAG)
        values={k.name:getattr(f,k.name) for k in fields(ModelFrame)}
        values.update(state=state,action_version=f.action_version+TAG)
        return RosterFrame(**values,snake_roster=book,lower=self.layer.original if book is not None else None)

    def step(self,action,*,frame_id,action_version,**kwargs):
        if not action_version.endswith(TAG):raise InterfaceMismatch('Different snake coordinate contract')
        with self._lock:
            return self.project(self.delegate.step(action,frame_id=frame_id,action_version=action_version.removesuffix(TAG),**kwargs))

from . import audit

SOURCES=('edition.py','session.py','roster.py','audit.py','geometry.py','integration.py','gym_env.py',
         '../registered_sentry_boundary/shared_cleanup.py','../registered_sentry_boundary/cleanup.cpp',
         '../registered_three_shapes/position.py','../registered_three_shapes/physical.cpp',
         '../../death_family/thief_rewards/observation/build.py')

def wrap(parent):
    old=parent.interface_signature()
    if old.observation_dimension!=3657 or old.actions!=224 or TAG in old.action_version:
        raise InterfaceMismatch('Expected exactly one original roster layer on a 3657/224 candidate')
    def make_engine(**kwargs):
        return session.install_engine(parent.make_engine(**kwargs))
    def make_session(engine=None):
        e=make_engine() if engine is None else session.install_engine(engine)
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():
        h=sha256()
        for name in SOURCES:
            h.update(name.encode())
            h.update(sha256((HERE/name).read_bytes()).digest())
        def pin(value):return sha256(value.encode()+h.digest()).hexdigest()
        return replace(old,state_version=old.state_version+TAG,state_sha256=pin(old.state_sha256),
            state_decoder_sha256=pin(old.state_decoder_sha256),action_version=old.action_version+TAG,
            action_adapter_version=old.action_adapter_version+TAG,action_coordinates=old.action_coordinates+TAG,
            action_contract_sha256=pin(old.action_contract_sha256),action_source_sha256=pin(old.action_source_sha256))
    checks=SimpleNamespace(audit_frame=lambda f:audit.frame(f,parent),
        audit_transition=lambda b,a,n:audit.transition(b,a,n,parent))
    return SimpleNamespace(__name__=parent.__name__+'.snake_roster',__file__=__file__,parent_edition=parent,
        make_engine=make_engine,make_session=make_session,interface_signature=signature,checks=checks)

runtime=wrap(base)
parent_edition=runtime.parent_edition
make_engine=runtime.make_engine
make_session=runtime.make_session
interface_signature=runtime.interface_signature
checks=runtime.checks
