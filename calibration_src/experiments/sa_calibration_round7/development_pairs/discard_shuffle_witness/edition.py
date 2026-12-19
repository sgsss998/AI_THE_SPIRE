"""Exact v79 composition, with the corrective discard version installed in place of v1."""
from types import SimpleNamespace
from functools import lru_cache
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ... import verified_death_and_bowl_rewards as v79
from ...late_shops.courier.training import candidate as process
from ...ordinary_pairs.reward_inventory.map_return.integration.compose import wrap as returned
from ...opening_inventory import version
from .candidate import wrap
ordinary = wrap(v79.previous)
make_core_engine = bind(v79.make_engine,parent=ordinary)
make_core_session = bind(v79.make_session, parent=ordinary, make_engine=make_core_engine)
@lru_cache
def core_signature():
    return version(ordinary.interface_signature(),make_core_session,v79.TAG,v79.SOURCES)
core = SimpleNamespace(__name__=__name__+'.core', make_engine=make_core_engine, make_session=make_core_session,
                       interface_signature=core_signature, checks=ordinary.checks)
upstream = process.wrap(core,core.checks)
map_return_parent=upstream
edition = returned(upstream,upstream.interface_signature())
make_engine, make_session = edition.make_engine, edition.make_session
interface_signature, checks = edition.interface_signature, edition.checks
