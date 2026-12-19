"""Add five actual pending enemy moves while Runic Dome hides the intent icons."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import json

from experiments.sa_calibration_round5.reference import sha
from . import combat_targets_and_loot as parent
from .dome.observation import pending

HERE = Path(__file__).resolve().parent
TAG = "+r7-hidden-enemy-moves-v35"
make_engine = parent.make_engine


class Session(parent.parent.bonfire_offerings.Session):
    def project(self,frame):
        state = frame.state
        if len(state.vector)!=3168:
            raise ValueError("Expected the full parent state")
        return replace(frame,state=replace(state,vector=state.vector+pending(self.engine,frame),
                                           state_version=state.state_version+TAG))


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    return Session(parent.make_session(engine),engine)


def interface_signature():
    old = parent.interface_signature()
    sources = {name:sha(HERE/name) for name in ("hidden_enemy_moves.py","dome/observation.py","dome/schema.json")}
    def derive(previous):
        return sha256(json.dumps([previous,sources],sort_keys=True).encode()).hexdigest()
    sig = replace(old,state_version=old.state_version+TAG,observation_dimension=3173,
                  state_sha256=derive(old.state_sha256),state_decoder_sha256=derive(old.state_decoder_sha256))
    first = make_session().reset(1)
    sig.assert_model_dimensions(len(first.state.vector),len(first.supported_actions))
    if first.state.state_version!=sig.state_version or any(first.state.vector[3168:]):
        raise ValueError("Unexpected initial move observation")
    return sig
