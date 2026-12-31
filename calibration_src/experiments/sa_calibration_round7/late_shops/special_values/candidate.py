from dataclasses import replace
from .. import candidate as parent
from . import session
TAG='+original-shop-counters-v1'
def make_engine(**kw):return session.install(parent.make_engine(**kw))
class Session(parent.Projected):
    def project(self,frame):
        f=parent.session.project(frame,self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(parent.make_session(e),e)
def interface_signature():
    return parent.version(parent.interface_signature(),make_session,TAG,('late_shops/special_values/ORIGINAL.json','late_shops/special_values/session.py','late_shops/special_values/candidate.py'))
