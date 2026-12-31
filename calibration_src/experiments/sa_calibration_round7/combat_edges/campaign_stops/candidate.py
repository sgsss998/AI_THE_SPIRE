from dataclasses import replace
from ... import linked_treasures as base
from .match import MatchingMixin
TAG="+matching-relic-inventory"
class Engine(MatchingMixin,base.Engine):pass
def make_engine(**kw):return base.bottle.install(base.configure(Engine(**kw)))
class Session(base.Session):
    def stamp(self,frame):
        f=super().stamp(frame)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(base.assemble(e),e)
def interface_signature():return base.version(base.interface_signature(),make_session,TAG,("combat_edges/campaign_stops/match.py","combat_edges/campaign_stops/candidate.py"))
