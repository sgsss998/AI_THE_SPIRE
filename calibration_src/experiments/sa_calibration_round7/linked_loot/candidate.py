from dataclasses import replace
from ..elite_loot import candidate as parent
from .purse import LooterMixin

TAG='+looter-ordinary-relics-v1'
class Setup(LooterMixin,parent.Setup):pass
class Engine(parent.Engine):setup_class=Setup
def make_engine(**kw):return parent.parent.parent.configure(Engine(**kw))
class Session(parent.Session):
    @staticmethod
    def stamp(frame):
        f=parent.Session.stamp(frame)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parent.parent.parent.assemble(engine),engine)
def interface_signature():
    return parent.parent.parent.version(parent.interface_signature(),make_session,TAG,('linked_loot/purse.py','linked_loot/candidate.py'))
