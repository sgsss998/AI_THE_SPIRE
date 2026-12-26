from .. import physical_rewards as parent
from .expanded import AdditionalMonsterRewards
from .ambush import Ambush
from .mushroom_reward import MushroomRewardMixin
from .split_boss import attach as attach_split
from dataclasses import replace


class Setup(MushroomRewardMixin,AdditionalMonsterRewards,parent.Setup):
    pass


class Engine(parent.Engine):
    setup_class=Setup


def make_engine(**kw):
    return parent.configure(Engine(**kw))


class Session(parent.Session):
    def _publish(self,f):
        out=super()._publish(f)
        self._latest=replace(out,state=replace(out.state,state_version=out.state.state_version+'+retail-horn-cleat-v1'))
        return self._latest


def make_session(engine=None):
    return Ambush(attach_split(parent.assemble(make_engine() if engine is None else engine,Session)))


def interface_signature():
    return parent.version(parent.interface_signature(),make_session,'+retail-horn-cleat-v1',('combat_rewards/expanded.py','combat_rewards/ambush.py','combat_rewards/mushroom_reward.py','combat_rewards/split_boss.py'))
