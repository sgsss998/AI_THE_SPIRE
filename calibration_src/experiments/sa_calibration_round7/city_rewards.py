"""City campfires, additional boss rewards, and physical rows during Gremlin summons."""
from dataclasses import replace
from . import combat_instances as combat, physical_selections as parent
from .combat_edges.campaign_stops.match_potions import MatchPotionMixin
from .deep_state.gremlin_summons.session import attach as attach_summons
from .reward_family.card_bundles import CardBundleMixin
from .reward_family.rest_cards import RestCardsMixin

TAG="+r7-city-rewards-v23"


class Setup(CardBundleMixin,parent.Setup):
    pass


class Engine(RestCardsMixin,MatchPotionMixin,parent.Engine):
    setup_class=Setup


def make_engine(*,neow_curse_timing="settled"):
    base=parent.parent
    engine=base.install_bottle(base.configure(Engine(neow_curse_timing=neow_curse_timing)))
    return parent.extra.install(base.install_shop(engine))


class Session(parent.Session):
    def _publish(self,frame):
        frame=super()._publish(frame)
        self._public=replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))
        return self._public


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    owner=parent.attach_skills(combat.attach_descendants(combat.attach_choices(combat.assemble(engine))))
    session=Session(combat.Session(combat.NativeRows(owner,engine),engine),engine)
    return attach_summons(parent.attach_gremlin_setup(parent.parent.attach_fungus(session)),engine)


def interface_signature():
    return parent.parent.version(parent.interface_signature(),make_session,TAG,(
        "city_rewards.py","reward_family/card_bundles.py","reward_family/rest_cards.py",
        "deep_state/gremlin_summons/session.py","combat_edges/campaign_stops/match_potions.py",
    ))
