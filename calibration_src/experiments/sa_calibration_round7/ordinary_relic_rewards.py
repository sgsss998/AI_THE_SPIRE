"""Use the original relic equip effects at combat and treasure reward boundaries."""
from dataclasses import replace
from . import combat_instances as parent
from .reward_family.certified import CertifiedRewardsMixin

TAG = "+r7-original-relic-pickups-v20"


class Setup(CertifiedRewardsMixin,parent.Engine.setup_class):
    pass


class Engine(parent.Engine):
    setup_class = Setup


def make_engine(*,neow_curse_timing="settled"):
    return parent.install(parent.configure(Engine(neow_curse_timing=neow_curse_timing)))


class Session(parent.GremlinTargets):
    def _publish(self,frame):
        frame = super()._publish(frame)
        self._public = replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))
        return self._public


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    owner = parent.attach_descendants(parent.attach_choices(parent.assemble(engine)))
    return Session(parent.Session(parent.NativeRows(owner,engine),engine),engine)


def interface_signature():
    return parent.version(parent.interface_signature(),make_session,TAG,(
        "ordinary_relic_rewards.py","reward_family/certified.py","event_results/PASSIVE.json",
    ))
