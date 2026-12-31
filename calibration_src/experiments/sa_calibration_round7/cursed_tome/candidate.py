from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import orb_cards as base
from ..deep_state.city_parties.session import attach as parties
from ..deep_state.bronze_boss.orb_death import attach as orbs
from .session import TomeMixin,install,project

v28=base.parent
class Setup(TomeMixin,v28.Setup):pass
class Engine(v28.Engine):setup_class=Setup

create=_local_dependencies(v28.build,Engine=Engine)
def make_engine(*,neow_curse_timing='settled'):
    return install(v28.lightning.install(v28.parent.parent.legacy.install(create(neow_curse_timing=neow_curse_timing))))


class Session(base.Session):
    def _project(self,frame):return project(super()._project(frame),self.engine)


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parties(orbs(v28.make_session(engine))),engine)
