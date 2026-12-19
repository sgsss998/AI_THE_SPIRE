from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_library_effects import core_entry as builder
from ..registered_dagger_roster.integration import geometry_for
from . import session
from ..registered_bottled_adventurer import candidate as adventurer
from ..registered_combat_and_merchant_gifts import edition

parent=adventurer.wrap(edition)
parent.parent_edition=edition
parent.geometry=geometry_for(parent,edition.geometry)
FILES=tuple('development_pairs/registered_city_library_choices/'+name for name in ('session.py','candidate.py'))
wrap=bind(builder.wrap,session=session,TAG='+library-canonical-periapt-books-v1',FILES=FILES)
runtime=wrap(parent)
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
