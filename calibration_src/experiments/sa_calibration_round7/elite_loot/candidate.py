from dataclasses import replace
from ..special_loot import latest as parent
from .session import EliteLootMixin

TAG='+physical-elite-relic-v1'

class Setup(EliteLootMixin,parent.Setup):pass
class Engine(parent.Engine):setup_class=Setup
def make_engine(**kw):return parent.parent.configure(Engine(**kw))
class Session(parent.Session):
    @staticmethod
    def stamp(frame):
        f=parent.Session.stamp(frame)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parent.parent.assemble(engine),engine)
def interface_signature():
    return parent.parent.version(parent.interface_signature(),make_session,TAG,('elite_loot/session.py','elite_loot/candidate.py'))
