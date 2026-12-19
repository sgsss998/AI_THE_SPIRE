"""S3152: the physical matching table and the player's facing between Shield and Spear."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from threading import RLock

from experiments.sa_calibration_round5.reference import sha
from . import board_and_campfire
from .deep_state.facing import facing
from .match_board.observation import faces

TAG = "+r7-physical-board-and-facing-v13"
HERE = Path(__file__).resolve().parent
make_engine = board_and_campfire.make_engine


def project(engine, frame):
    values = frame.state.vector
    if len(values) != 3127 or len(frame.supported_actions) != 193:
        raise ValueError("Expected the S3127/A193 parent interface")
    suffix = faces(engine,frame)+(facing(engine,frame),)
    if len(suffix) != 25:
        raise ValueError("Expected twelve card identities and upgrade flags plus the facing")
    return replace(frame,state=replace(frame.state,vector=values+suffix,state_version=frame.state.state_version+TAG))


class Session:
    def __init__(self, delegate, engine):
        self.delegate = delegate
        self.engine = engine
        self._lock = RLock()

    def __getattr__(self, name):
        return getattr(self.delegate,name)

    def reset(self, *args, **kwargs):
        with self._lock:
            return project(self.engine,self.delegate.reset(*args,**kwargs))

    def reset_fixture(self, *args, **kwargs):
        with self._lock:
            return project(self.engine,self.delegate.reset_fixture(*args,**kwargs))

    def step(self, *args, **kwargs):
        with self._lock:
            return project(self.engine,self.delegate.step(*args,**kwargs))


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    return Session(board_and_campfire.make_session(engine),engine)


def interface_signature():
    parent = board_and_campfire.interface_signature()
    paths = ("decision_details.py","decision_details_schema.json","match_board/faces.cpp","match_board/observation.py",
             "deep_state/facing.cpp","deep_state/facing.py","death_family/thief_rewards/observation/build.py")
    sources = {name:sha(HERE/name) for name in paths}
    def derive(earlier):
        return sha256(json.dumps([earlier,sources],sort_keys=True).encode()).hexdigest()
    sig = replace(parent,observation_dimension=3152,state_version=parent.state_version+TAG,
                  state_sha256=derive(parent.state_sha256),state_decoder_sha256=derive(parent.state_decoder_sha256))
    frame = make_session().reset(1)
    sig.assert_model_dimensions(len(frame.state.vector),len(frame.supported_actions))
    assert sig.state_version == frame.state.state_version
    return sig
