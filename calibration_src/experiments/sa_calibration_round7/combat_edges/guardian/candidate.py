from dataclasses import replace
from ..boss_purse import expanded as base
from .session import attach, Final

TAG = "+guardian-combat-cues"


class Setup(base.horn.MushroomRewardMixin, base.Setup):
    pass


class Engine(base.Engine):
    setup_class = Setup


def make_engine(**kwargs):
    return base.horn.parent.configure(Engine(**kwargs))


class Session(base.Session):
    def _publish(self, frame):
        f = super()._publish(frame)
        self._latest = replace(
            f, state=replace(f.state, state_version=f.state.state_version + TAG)
        )
        return self._latest


def make_session(engine=None):
    e = make_engine() if engine is None else engine
    owner = base.horn.attach_split(base.horn.parent.assemble(e, Session))
    return Final(base.horn.Ambush(attach(owner)), e)


def interface_signature():
    return base.horn.parent.version(
        base.interface_signature(),
        make_session,
        TAG,
        (
            "combat_edges/guardian/session.py",
            "combat_edges/guardian/candidate.py",
            "combat_rewards/mushroom_reward.py",
            "combat_rewards/split_boss.py",
        ),
    )
