from dataclasses import replace
from ..price_rules import candidate as parent
from .. import session as retail
from ..candidate import Projected,version
from . import session,orrery
TAG='+r7-store-bottle-gifts-v1'
def make_engine(**kw):return orrery.install(session.install(parent.make_engine(**kw)))
class Session(Projected):
    def project(self,frame):
        f=retail.project(frame,self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(parent.make_session(e),e)
def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,('late_shops/gifts/session.py','late_shops/gifts/merchant.cpp','late_shops/gifts/orrery.py','late_shops/gifts/CARD_RECEIPTS.json','late_shops/gifts/candidate.py','shop_range/followup/ORIGINAL.json'))
