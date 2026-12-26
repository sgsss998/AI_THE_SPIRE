"""Append the original Panache countdown without moving a parent value or changing actions."""
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round7.bonfire_offerings import Session as Projected
from experiments.sa_calibration_round7.ordinary_pairs.reward_inventory.map_return.integration import geometry as parent_geometry
from .. import counter
P=Path(__file__).resolve().parent
TAG='+r7-panache-remaining-s1-v1'
INDEX=3445
SOURCES=(P/'compose.py',P/'SCHEMA.json',P.parent/'counter.py',P.parent/'count.cpp')

def project(engine,frame):
    if len(frame.state.vector)!=INDEX or len(frame.supported_actions)!=224:
        raise ValueError('Panache requires the 3445-field, 224-action parent')
    v=frame.state.vector
    active=not frame.done and bool(v[7]) and bool(v[974])
    n=counter.observer().read(engine._source._env,frame.engine_steps) if active else 0
    return replace(frame,state=replace(frame.state,vector=frame.state.vector+(n,),state_version=frame.state.state_version+TAG))

class Public(Projected):
    def project(self,frame):
        self.parent_frame=frame
        return project(self.engine,frame)

def trimmed(frame):
    if len(frame.state.vector)!=INDEX+1 or not frame.state.state_version.endswith(TAG):
        raise ValueError('Unregistered Panache state shape or version')
    state=replace(frame.state,vector=frame.state.vector[:INDEX],state_version=frame.state.state_version.removesuffix(TAG))
    return replace(frame,state=state)

def bind_checks(checks):
    def audit(frame):
        base=trimmed(frame)
        issues=list(checks.audit_frame(base))
        v=frame.state.vector
        active=not frame.done and bool(v[7]) and bool(v[974])
        n=v[INDEX]
        allowed=(1,2,3,4,5) if active else (0,)
        if n not in allowed:
            issues.append(dict(kind='panache_countdown',expected=allowed,actual=n))
        return issues
    def transition(before,action,after):
        return checks.audit_transition(trimmed(before),action,trimmed(after))
    return SimpleNamespace(audit_frame=audit,audit_transition=transition)

def wrap(parent,parent_signature=None):
    old=parent.interface_signature()
    if parent_signature is not None and old.metadata()!=parent_signature.metadata():
        raise ValueError('Declared parent lock differs from the installed runtime')
    with parent_geometry.for_runtime(parent):
        shape=parent_geometry.describe(old)
        if (shape.width,shape.actions,shape.seven,shape.extra_at,parent_geometry.smoke_offset(shape))!=(INDEX,224,True,3323,3429):
            raise ValueError('Incompatible physical parent for the appended Panache value')
    def make_session(engine=None):
        e=parent.make_engine() if engine is None else engine
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():
        provenance='|'.join(sha256(f.read_bytes()).hexdigest() for f in SOURCES)
        def digest(field):return sha256((field+TAG+provenance).encode()).hexdigest()
        return replace(old,observation_dimension=INDEX+1,state_version=old.state_version+TAG,
                       state_sha256=digest(old.state_sha256),state_decoder_sha256=digest(old.state_decoder_sha256))
    return SimpleNamespace(__name__=parent.__name__+'.panache_countdown',__file__=__file__,panache_parent=parent,
                           make_engine=parent.make_engine,make_session=make_session,interface_signature=signature,
                           checks=bind_checks(parent.checks))
