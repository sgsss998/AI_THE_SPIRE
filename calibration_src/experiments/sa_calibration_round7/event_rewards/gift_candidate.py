from . import candidate as base
from .gifts import GiftRewardMixin,project_bell
from dataclasses import replace


class Setup(GiftRewardMixin,base.Setup):
    pass


class Engine(base.Engine):
    setup_class=Setup


def make_engine(**kwargs):
    engine=Engine(**kwargs)
    parent=base.parent
    battle=parent.parent.battle
    battle.install_shop(engine)
    battle.bind_box(engine)
    battle.parent.install_card_shelf(engine)
    battle.install_merchandise(engine)
    parent.install_door(engine)
    return parent.parent.install_opening(engine)


class Session(base.Session):
    def _publish(self,frame):
        out=project_bell(super()._publish(frame))
        self._latest=replace(out,state=replace(out.state,state_version=out.state.state_version+'+neow-gift-rows-v1'))
        return self._latest


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(base.parent.parent.make_session(engine),engine)
