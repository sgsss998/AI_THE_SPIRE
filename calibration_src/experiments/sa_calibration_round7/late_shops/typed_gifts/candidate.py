from dataclasses import replace
from ..payment import current_base as parent
from ..candidate import Projected, version
from ...shop_orrery import session as gifts
from . import session

TAG = '+r7-typed-merchant-gifts-v1'
def make_engine(**kw): return session.install(parent.make_engine(**kw))

class Session(Projected):
    def project(self, frame):
        f = gifts.project(frame, self.engine)
        return replace(f, state=replace(f.state, state_version=f.state.state_version+TAG))

def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    return Session(parent.make_session(engine), engine)

def interface_signature():
    return version(parent.interface_signature(), make_session, TAG, ('late_shops/typed_gifts/session.py','late_shops/typed_gifts/candidate.py'))
