"""Keep original enemy positions at death and verified permanent shop slots."""
from dataclasses import replace
from . import split_and_forge as parent
from .split_objects import ending
from .late_shops.remaining_goods import session as goods
from .opening_inventory import version

TAG = '+r7-split-ending-v62'

def make_engine(*,neow_curse_timing='settled'):
    return goods.install(parent.make_engine(neow_curse_timing=neow_curse_timing))

class Session(ending.Session):
    def project(self,frame):
        result = goods.project(super().project(frame),self.engine)
        return replace(result,state=replace(result.state,state_version=result.state.state_version+TAG))

def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    return Session(parent.make_session(engine),engine)

def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,('split_ending.py','split_objects/ending.py','late_shops/remaining_goods/session.py'))
