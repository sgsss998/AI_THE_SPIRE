"""Compose a specific concrete environment type using the original versioned construction order."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import books_and_gifts,city_claims


def factory(engine_type):
    core=_local_dependencies(city_claims.build,Engine=engine_type)
    claims=_local_dependencies(city_claims.make_engine,build=core)
    return _local_dependencies(books_and_gifts.make_engine,build=claims)
