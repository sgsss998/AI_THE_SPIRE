from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..city_parties import companion_build as city
from .session import attach
base=city.base
make_engine=base.make_engine
elite=base.city_claims.elite
def v28(engine):
    return attach(elite.make_session(engine),engine)
v30=_local_dependencies(city.v30,elite=SimpleNamespace(make_session=v28))
v31=_local_dependencies(city.v31,parent=SimpleNamespace(make_session=v30))
v32=_local_dependencies(city.v32,parent=SimpleNamespace(make_session=v31))
assemble=_local_dependencies(city.assemble,parent=SimpleNamespace(make_session=v32))
def make_session(engine=None):
    return assemble(make_engine() if engine is None else engine)
