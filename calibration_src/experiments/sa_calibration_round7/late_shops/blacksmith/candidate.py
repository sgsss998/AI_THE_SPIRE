from dataclasses import replace
from ..egg_shelves import candidate as parent
from ..candidate import Projected,version
from .. import session as retail
from . import session
TAG='+r7-shop-whetstone-v1'
def make_engine(**kw):return session.install(parent.make_engine(**kw))
class Session(Projected):
    def project(self,frame):
        f=retail.project(frame,self.engine);return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(parent.make_session(e),e)
def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,('late_shops/blacksmith/session.py','late_shops/blacksmith/candidate.py','late_shops/price_rules/ORIGINAL.json','elite_loot/ORIGINAL.json','shop_range/followup/effects.py','shop_range/followup/physical.cpp'))
