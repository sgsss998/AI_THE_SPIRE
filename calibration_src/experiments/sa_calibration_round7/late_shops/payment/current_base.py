from dataclasses import replace
from ... import shop_gifts_and_pickers as parent
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from ...shop_range.followup import session as purge
from . import session
TAG='+locally-verified-merchant-spend'
def make_engine(**kw):return session.install(parent.make_engine(**kw))
class Session(Projected):
    def project(self,f):
        f=purge.project(f,self.engine);return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(parent.make_session(e),e)
def interface_signature():return version(parent.interface_signature(),make_session,TAG,('late_shops/payment/session.py','late_shops/payment/purge.cpp','late_shops/payment/current_base.py'))
