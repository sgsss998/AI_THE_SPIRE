from dataclasses import replace
from ... import first_act_bosses as parent
from .session import SingleMemoryMixin

TAG='+single-liquid-memories-v1'
class Engine(SingleMemoryMixin,parent.Engine):pass
def make_engine(**kw):return parent.configure(Engine(**kw))
class Session(parent.Session):
    @staticmethod
    def stamp(frame):
        f=parent.Session.stamp(frame)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parent.assemble(engine),engine)
def interface_signature():return parent.version(parent.interface_signature(),make_session,TAG,('liquid_memories/single/session.py','liquid_memories/single/candidate.py','liquid_memories/single/physical.cpp'))
