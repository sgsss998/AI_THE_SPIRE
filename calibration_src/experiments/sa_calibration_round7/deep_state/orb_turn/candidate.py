from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..collector import with_torches as prior
from ..regrow import session as regrow,shapes
from . import session
make_engine=prior.make_engine
v30=_local_dependencies(prior.v30,orb_death=session)
v31=_local_dependencies(prior.v31,parent=SimpleNamespace(make_session=v30))
v32=_local_dependencies(prior.v32,parent=SimpleNamespace(make_session=v31))
assemble=_local_dependencies(prior.assemble,parent=SimpleNamespace(make_session=v32))
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return shapes.attach(regrow.attach(assemble(engine)))
