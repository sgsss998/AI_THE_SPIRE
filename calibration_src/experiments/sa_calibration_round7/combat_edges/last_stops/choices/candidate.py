from dataclasses import replace
from .. import candidate as parent
from .session import CombatChoiceMixin, attach
from .... import first_act_bosses as base

TAG="+three-combat-pickers-v1"
class Engine(CombatChoiceMixin, base.Engine):pass

def make_engine(**kw):return base.configure(Engine(**kw))

class Session(parent.Session):
    @staticmethod
    def stamp(f):
        f=parent.Session.stamp(f)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))

def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(attach(parent.attach(base.assemble(e))),e)

def interface_signature():
    return base.version(parent.interface_signature(),make_session,TAG,("combat_edges/last_stops/choices/session.py","combat_edges/last_stops/choices/physical.cpp","combat_edges/last_stops/choices/candidate.py"))
