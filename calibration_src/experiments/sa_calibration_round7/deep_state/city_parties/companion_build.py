"""Install the city combat-target rules in the same slot as the frozen release."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ... import books_and_gifts as base
from . import companions

make_engine=base.make_engine
v30=_local_dependencies(base.city_claims.make_session,parties=companions)
v31=_local_dependencies(base.bonfire_offerings.make_session,parent=SimpleNamespace(make_session=v30))
v32=_local_dependencies(base.parent.make_session,parent=SimpleNamespace(make_session=v31))
assemble=_local_dependencies(base.make_session,parent=SimpleNamespace(make_session=v32))

def make_session(engine=None):
    return assemble(make_engine() if engine is None else engine)
