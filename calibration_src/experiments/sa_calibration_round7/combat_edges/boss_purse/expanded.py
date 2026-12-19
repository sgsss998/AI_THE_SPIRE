from dataclasses import replace
from ...combat_rewards import deep_candidate as horn
from . import candidate as parent


class Setup(horn.AdditionalMonsterRewards, parent.Setup):
    pass


class Engine(parent.Engine):
    setup_class = Setup


def make_engine(**kwargs):
    return horn.parent.configure(Engine(**kwargs))


class Session(parent.Session):
    def _publish(self, f):
        f = super()._publish(f)
        self._latest = replace(
            f,
            state=replace(
                f.state,
                state_version=f.state.state_version + "+archived-cleat-and-ambush",
            ),
        )
        return self._latest


def make_session(engine=None):
    return horn.Ambush(
        horn.parent.assemble(make_engine() if engine is None else engine, Session)
    )


def interface_signature():
    return horn.parent.version(
        parent.interface_signature(),
        make_session,
        "+archived-cleat-and-ambush",
        (
            "combat_rewards/expanded.py",
            "combat_rewards/ambush.py",
            "combat_edges/boss_purse/expanded.py",
        ),
    )
