"""Development projection over the parent runtime without changing its input coordinates."""
from .. import combat_targets_and_loot as parent
from .session import project

make_engine=parent.make_engine

class Reviewed:
    def __init__(self,delegate,engine):
        self.delegate=delegate
        self.engine=engine

    def __getattr__(self,name):return getattr(self.delegate,name)
    def reset(self,*args,**kwargs):return project(self.delegate.reset(*args,**kwargs),self.engine)
    def step(self,*args,**kwargs):return project(self.delegate.step(*args,**kwargs),self.engine)


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Reviewed(parent.make_session(engine),engine)
