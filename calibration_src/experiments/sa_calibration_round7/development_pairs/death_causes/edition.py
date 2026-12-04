"""Install the corpse receipt below the discard handler so a later hand choice can see the checked casualty."""
from functools import lru_cache
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..discard_shuffle_witness import candidate as discard
from ... import verified_death_and_bowl_rewards as joined, verified_shuffle_and_jaw_thorns as jaws
from ...opening_inventory import version
from ...late_shops.courier.training import candidate as process
from ...ordinary_pairs.reward_inventory.map_return.integration.compose import wrap as returned
from .candidate import wrap
ordinary=discard.wrap(wrap(joined.previous))
make_combined_engine=bind(joined.make_engine,parent=ordinary)
make_combined_session=bind(joined.make_session,parent=ordinary,make_engine=make_combined_engine)
@lru_cache
def combined_signature():
    return version(ordinary.interface_signature(),make_combined_session,joined.TAG,joined.SOURCES)
combined=SimpleNamespace(__name__=__name__+'.combined',make_engine=make_combined_engine,make_session=make_combined_session,
                         checks=ordinary.checks,interface_signature=combined_signature)
make_core_session=bind(jaws.make_session,previous=combined,make_engine=combined.make_engine)
@lru_cache
def core_signature():
    return version(combined.interface_signature(),make_core_session,jaws.TAG,jaws.SOURCES)
core=SimpleNamespace(__name__=__name__+'.core',make_engine=combined.make_engine,make_session=make_core_session,
                     checks=combined.checks,interface_signature=core_signature)
map_return_parent=process.wrap(core,core.checks)
edition=returned(map_return_parent,map_return_parent.interface_signature())
make_engine,make_session=edition.make_engine,edition.make_session
interface_signature,checks=edition.interface_signature,edition.checks
