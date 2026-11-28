from dataclasses import replace
from ..blacksmith import candidate as parent
from .. import session as retail
from ..candidate import Projected,version
from . import session
TAG='+r7-shop-membership-prices-v1'
def make_engine(**kw):return session.install(parent.make_engine(**kw))
class Session(Projected):
    def project(self,frame):
        f=retail.project(frame,self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(parent.make_session(e),e)
def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,('late_shops/price_rules/session.py','late_shops/price_rules/ORIGINAL.json','late_shops/price_rules/candidate.py'))
