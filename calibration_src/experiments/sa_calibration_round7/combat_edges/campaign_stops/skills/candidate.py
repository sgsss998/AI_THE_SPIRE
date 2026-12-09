from dataclasses import replace
from .... import combat_instances as base
from ..match import MatchingMixin
from .session import SkillPickerMixin,attach
from ..box import UpgradingBox
TAG="+hand-to-top-and-skills"
class Setup(UpgradingBox,base.Engine.setup_class):pass
class Engine(SkillPickerMixin,MatchingMixin,base.Engine):
    setup_class=Setup
def make_engine(**kw):return base.install(base.configure(Engine(**kw)))
class Session(base.GremlinTargets):
    def _publish(self,frame):
        f=super()._publish(frame);self._public=replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
        return self._public
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    owner=attach(base.attach_descendants(base.attach_choices(base.assemble(e))))
    return Session(base.Session(base.NativeRows(owner,e),e),e)
def interface_signature():return base.version(base.interface_signature(),make_session,TAG,("combat_edges/campaign_stops/skills/session.py","combat_edges/campaign_stops/skills/picker.cpp","combat_edges/campaign_stops/match.py","combat_edges/campaign_stops/box.py","combat_edges/campaign_stops/skills/candidate.py"))
