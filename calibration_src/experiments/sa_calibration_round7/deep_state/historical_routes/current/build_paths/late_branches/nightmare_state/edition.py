"""Expose instance-specific card values on top of any explicitly locked compatible parent."""
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from math import isfinite
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from experiments.sa_calibration_round7.bonfire_offerings import Session as Projected
from experiments.sa_calibration_round7.death_family.thief_rewards.observation.build import build
from .. import candidate as card_parent

HERE=Path(__file__).resolve().parent
TAG='+r7-card-instance-values-206-v1'
WIDTH=3652
START=3446
ZERO=(0,)*(WIDTH-START)
SOURCES=('state.cpp','schema.json','edition.py')

@lru_cache
def observer():
    with TemporaryDirectory() as temp:return build(temp,HERE/'state.cpp','_r7_card_instance_values')

def project(engine,frame):
    if len(frame.state.vector)!=START or len(frame.supported_actions)!=224:
        raise ValueError('Card-instance values require an S3446/A224 frame')
    raw=engine._source
    if raw._current is None or raw._current.engine_steps!=frame.engine_steps:
        raise ValueError('Card values and decision are from different steps')
    values=ZERO
    if frame.state.vector[7] and not frame.done:
        values=tuple(observer().read(raw._env,frame.engine_steps))
    return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG,
                                       vector=frame.state.vector+values))

def trimmed(frame):
    if len(frame.state.vector)!=WIDTH or not frame.state.state_version.endswith(TAG):
        raise ValueError('Expected the signed S3652 card-instance layout')
    return replace(frame,state=replace(frame.state,state_version=frame.state.state_version.removesuffix(TAG),
                                       vector=frame.state.vector[:START]))

class Session(Projected):
    def project(self,f):
        self.parent_frame=f
        return project(self.engine,f)

def checks_for(parent):
    def for_parent(frame):
        # The independently sealed Nightmare fix runs after the Panache dimension wrapper.
        # Its appended label only denotes the picker semantics; the 3446 state entries are unchanged.
        if parent is card_parent and frame.state.state_version.endswith(card_parent.TAG):
            return replace(frame,state=replace(frame.state,state_version=frame.state.state_version.removesuffix(card_parent.TAG)))
        return frame
    def audit(frame):
        base=trimmed(frame);issues=list(parent.checks.audit_frame(for_parent(base)));tail=frame.state.vector[START:]
        if frame.done or not frame.state.vector[7]:
            if any(tail):issues.append(dict(kind='card_instance_outside_battle'))
        elif any(not isfinite(n) or n!=int(n) or not -32768<=n<=32767 for n in tail):
            issues.append(dict(kind='card_instance_range'))
        else:
            for first,size,face,stride in ((0,10,1253,6),(10,64,1313,2),(74,64,1441,2),
                                           (138,64,1569,2),(202,4,1741,3)):
                for slot in range(size):
                    if tail[first+slot] and not base.state.vector[face+stride*slot]:
                        issues.append(dict(kind='card_value_without_entity',position=START+first+slot))
        return issues
    def transition(before,action,after):
        return parent.checks.audit_transition(for_parent(trimmed(before)),action,for_parent(trimmed(after)))
    return SimpleNamespace(audit_frame=audit,audit_transition=transition)

def wrap(parent,expected):
    old=parent.interface_signature()
    if old!=expected or old.observation_dimension!=START or old.actions!=224:
        raise ValueError('Unexpected parent signature or state/action width')
    def session(engine=None):
        e=parent.make_engine() if engine is None else engine
        return Session(parent.make_session(e),e)
    @lru_cache
    def signature():
        sources='|'.join(sha256((HERE/n).read_bytes()).hexdigest() for n in SOURCES)
        def derive(before):return sha256((before+TAG+sources).encode()).hexdigest()
        return replace(old,observation_dimension=WIDTH,state_version=old.state_version+TAG,
                       state_sha256=derive(old.state_sha256),state_decoder_sha256=derive(old.state_decoder_sha256))
    return SimpleNamespace(__name__=parent.__name__+'.card_instances',card_parent=parent,
                           make_engine=parent.make_engine,make_session=session,
                           interface_signature=signature,checks=checks_for(parent))

edition=wrap(card_parent,card_parent.interface_signature())
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
