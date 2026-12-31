"""Append the cards held by the two Bronze Orbs to the existing policy observation."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from experiments.sa_calibration_round5.reference import sha
from . import elite_and_campfire as parent
from .deep_state.bronze_boss.stasis import captured
from .decision_details import Session as ProjectedSession

TAG="+r7-bronze-orb-cards-v29"
HERE=Path(__file__).resolve().parent
make_engine=parent.make_engine


class Session(ProjectedSession):
    def _project(self,frame):
        v=frame.state.vector
        if len(v)!=3152 or len(frame.supported_actions)!=193:
            raise ValueError("Expected the S3152/A193 parent")
        held=captured(self.engine,frame)
        if len(held)!=16:
            raise ValueError("Expected two physical Bronze Orb card slots")
        return replace(frame,state=replace(frame.state,vector=v+held,state_version=frame.state.state_version+TAG))

    def reset(self,*args,**kwargs):
        with self._lock:
            return self._project(self.delegate.reset(*args,**kwargs))

    def reset_fixture(self,*args,**kwargs):
        with self._lock:
            return self._project(self.delegate.reset_fixture(*args,**kwargs))

    def step(self,*args,**kwargs):
        with self._lock:
            return self._project(self.delegate.step(*args,**kwargs))


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parent.make_session(engine),engine)


def interface_signature():
    old=parent.interface_signature()
    files=("orb_cards.py","stasis_schema.json","deep_state/bronze_boss/stasis.py","deep_state/bronze_boss/stasis.cpp",
           "death_family/thief_rewards/observation/build.py")
    sources={name:sha(HERE/name) for name in files}
    def derive(prior):
        return sha256(json.dumps([prior,sources],sort_keys=True).encode()).hexdigest()
    sig=replace(old,state_version=old.state_version+TAG,observation_dimension=3168,
                state_sha256=derive(old.state_sha256),state_decoder_sha256=derive(old.state_decoder_sha256))
    f=make_session().reset(1)
    sig.assert_model_dimensions(len(f.state.vector),len(f.supported_actions))
    assert sig.state_version==f.state.state_version and f.state.vector[3152:]==(0,)*16
    return sig
