from dataclasses import replace
from .. import opening_inventory as parent
from .session import OrdinaryMonsterRewardMixin
from .potion_click import PotionRewardMixin,public_mask


class Setup(PotionRewardMixin,OrdinaryMonsterRewardMixin,parent.Setup):
    pass


class Engine(parent.Engine):
    setup_class=Setup


def make_engine(**kwargs):
    return parent.parent.configure(Engine(**kwargs))


class Session(parent.Session):
    def _publish(self,f):
        f=public_mask(super()._publish(f),self.engine)
        self._latest=replace(f,state=replace(f.state,state_version=f.state.state_version+'+ordinary-reward-inventory-v1'))
        return self._latest


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parent.make_session(engine),engine)
