from ...development_rewards.deep import build as base
from . import session
def make_engine():return session.install(base.make_engine())
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    s=base.make_session(engine);prior=s.project
    s.project=lambda f:session.project(prior(f),engine)
    return s
