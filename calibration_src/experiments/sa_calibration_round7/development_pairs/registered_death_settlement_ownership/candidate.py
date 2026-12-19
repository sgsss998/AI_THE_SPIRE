from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_three_shapes import core_entry as builder
from ..registered_death_queue_families import candidate as prior
from ..registered_rooms_and_boss_gifts import edition as base
from ..registered_rewards_and_guardian.composition import compose
from . import ownership
adapter=SimpleNamespace(install_engine=ownership.install,install=lambda owner:owner)
FILES=prior.FILES+('development_pairs/registered_louse_choke/session.py','development_pairs/registered_louse_choke/counter.cpp',
                   'development_pairs/registered_death_settlement_ownership/candidate.py','development_pairs/registered_death_settlement_ownership/ownership.py')
wrap=bind(builder.wrap,session=adapter,TAG='+original-lethal-block-owned-v2',FILES=FILES)
def rules_for(rules):
    if rules.count(prior.wrap)!=1:raise ValueError('Exactly one original lethal-block rule is required')
    return tuple(wrap if rule is prior.wrap else rule for rule in rules)
rules=rules_for(base.rules)
runtime,geometry,SilentA20=compose(base.parent_geometry,rules)
make_engine,make_session,interface_signature,checks=runtime.make_engine,runtime.make_session,runtime.interface_signature,runtime.checks
