from dataclasses import replace
from ... import physical_rewards as parent
from .session import SingleLooter, project

TAG = "+single-looter-purse-with-tea"


class Setup(SingleLooter, parent.Setup):
    pass


class Engine(parent.Engine):
    setup_class = Setup


def make_engine(**kwargs):
    return parent.configure(Engine(**kwargs))


class Session(parent.Session):
    def _publish(self, frame):
        f = project(self.engine, super()._publish(frame))
        self._latest = replace(
            f, state=replace(f.state, state_version=f.state.state_version + TAG)
        )
        return self._latest


def make_session(engine=None):
    e = make_engine() if engine is None else engine
    return parent.assemble(e, Session)


def interface_signature():
    return parent.version(
        parent.interface_signature(),
        make_session,
        TAG,
        ("combat_edges/boss_purse/session.py", "combat_edges/boss_purse/candidate.py"),
    )
