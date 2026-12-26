from dataclasses import replace
from .. import city_and_endgame as parent
from ..bonfire_offerings import Session as Projected
from ..opening_inventory import version
from . import session

TAG='+original-shop-purchase-v1'
def make_engine(**kw):return session.install(parent.make_engine(**kw))
class Session(Projected):
    def project(self,frame):
        f=session.project(frame,self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parent.make_session(engine),engine)
def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,('late_shops/PERMISSIONS.json','late_shops/candidate.py','late_shops/session.py'))
