"""Shop purchases, the physical returned-gold reward and the City Fungi Beast death."""
from dataclasses import replace
from . import ordinary_relic_rewards as parent
from .deep_state.fungal_parasite.session import attach as attach_fungus
from .linked_loot.bottle import install as install_bottle
from .opening_inventory import version
from .reward_family.returned_gold import ReturnedGoldMixin
from .shop_range.session import install as install_shop, project as shop_view
from .transactions import configure

TAG = "+r7-shops-and-purses-v21"


class Setup(ReturnedGoldMixin,parent.Setup):
    pass


class Engine(parent.Engine):
    setup_class = Setup


def make_engine(*,neow_curse_timing="settled"):
    return install_shop(install_bottle(configure(Engine(neow_curse_timing=neow_curse_timing))))


class Session(parent.Session):
    def _publish(self,frame):
        frame = shop_view(super()._publish(frame),self.engine)
        self._public = replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))
        return self._public


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    base = parent.parent
    owner = base.attach_descendants(base.attach_choices(base.assemble(engine)))
    return attach_fungus(Session(base.Session(base.NativeRows(owner,engine),engine),engine))


def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,(
        "stores_and_purses.py","reward_family/returned_gold.py","shop_range/session.py","deep_state/fungal_parasite/session.py",
    ))
