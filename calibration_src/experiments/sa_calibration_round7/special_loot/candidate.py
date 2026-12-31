from dataclasses import replace
from ..combat_rewards import deep_candidate as parent
from .session import SpecialLootMixin
from .smoke import SmokeLootMixin


class Setup(SmokeLootMixin,SpecialLootMixin,parent.Setup):pass


class Engine(parent.Engine):setup_class=Setup


def make_engine(**kwargs):return parent.parent.configure(Engine(**kwargs))


class Session(parent.Session):
    def _publish(self,frame):
        out=super()._publish(frame)
        self._latest=replace(out,state=replace(out.state,state_version=out.state.state_version+'+physical-special-loot-v1'))
        return self._latest


def make_session(engine=None):
    return parent.Ambush(parent.attach_split(parent.parent.assemble(make_engine() if engine is None else engine,Session)))


def interface_signature():
    return parent.parent.version(parent.interface_signature(),make_session,'+physical-special-loot-v1',('special_loot/session.py','special_loot/smoke.py','special_loot/candidate.py'))
