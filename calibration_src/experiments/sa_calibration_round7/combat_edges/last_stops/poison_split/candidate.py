from dataclasses import replace
from .... import first_act_bosses as base
from .session import attach
TAG="+turn-start-poison-split"
make_engine=base.make_engine
class Session(base.Session):
    @staticmethod
    def stamp(f):
        f=base.Session.stamp(f)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(attach(base.assemble(e)),e)
def interface_signature():
    return base.version(base.interface_signature(),make_session,TAG,("combat_edges/last_stops/poison_split/session.py","combat_edges/last_stops/poison_split/candidate.py"))
