"""One Silent A20 game with settled Neow choices and linked chest rewards."""
from threading import RLock

from experiments.combined_neow_640.session import NeowEngine
from experiments.neow_reward_640.mask import CurseMaskSession
from experiments.treasure_reward_640.session import TreasureSession, TreasureSetup


class ReviewedEngine(NeowEngine):
    setup_class = TreasureSetup


class ReviewedSession(TreasureSession):
    def __init__(self, delegate):
        self.delegate = CurseMaskSession(delegate)
        self._frame = None
        self._lock = RLock()

    def __getattr__(self, name):
        return getattr(self.delegate, name)


def attach(delegate):
    return ReviewedSession(delegate)


def make_session(engine=None):
    from silent_env.silent_a20 import _base_session

    backing = ReviewedEngine() if engine is None else engine
    if not isinstance(backing, ReviewedEngine):
        raise TypeError("Expected the reviewed Neow and treasure backend")
    return attach(_base_session(backing))
