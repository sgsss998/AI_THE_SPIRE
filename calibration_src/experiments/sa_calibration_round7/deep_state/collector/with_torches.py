from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import candidate as first,torch
make_engine=first.make_engine
v30=_local_dependencies(first.v30,parties=torch)
v31=_local_dependencies(first.v31,parent=SimpleNamespace(make_session=v30))
v32=_local_dependencies(first.v32,parent=SimpleNamespace(make_session=v31))
assemble=_local_dependencies(first.assemble,parent=SimpleNamespace(make_session=v32))
def make_session(engine=None):
    return assemble(make_engine() if engine is None else engine)
