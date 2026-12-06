"""Repeatable card, event and store selections, including original shop cancel controls."""
from dataclasses import replace
from . import combat_instances as combat, stores_and_purses as parent
from .combat_edges.campaign_stops.box import UpgradingBox
from .combat_edges.campaign_stops.match import MatchingMixin
from .combat_edges.campaign_stops.skills.session import SkillPickerMixin, attach as attach_skills
from .deep_state.gremlin_setup.session import attach as attach_gremlin_setup
from .shop_range.followup import session as extra

TAG = "+r7-physical-selections-v22"


class Setup(UpgradingBox,parent.Setup):
    pass


class Engine(SkillPickerMixin,MatchingMixin,parent.Engine):
    setup_class = Setup


def make_engine(*,neow_curse_timing="settled"):
    e = parent.install_bottle(parent.configure(Engine(neow_curse_timing=neow_curse_timing)))
    return extra.install(parent.install_shop(e))


class Session(parent.Session):
    def _publish(self,frame):
        f = extra.project(super()._publish(frame),self.engine)
        self._public = replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
        return self._public


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    owner = attach_skills(combat.attach_descendants(combat.attach_choices(combat.assemble(engine))))
    session = Session(combat.Session(combat.NativeRows(owner,engine),engine),engine)
    return attach_gremlin_setup(parent.attach_fungus(session))


def interface_signature():
    return parent.version(parent.interface_signature(),make_session,TAG,(
        "physical_selections.py","combat_edges/campaign_stops/box.py","combat_edges/campaign_stops/match.py",
        "combat_edges/campaign_stops/skills/session.py","combat_edges/campaign_stops/skills/picker.cpp",
        "shop_range/followup/session.py","shop_range/followup/effects.py","shop_range/followup/physical.cpp",
        "shop_range/followup/ORIGINAL.json","deep_state/gremlin_setup/session.py",
    ))
