"""Share the established queued-potion rule with three living Sentries."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_three_shapes import core_entry as builder
from ..registered_rewards_and_guardian.composition import compose
from ..registered_book_and_event_transforms import edition as base
from . import session

FILES=tuple('development_pairs/registered_round22_offer/'+k for k in ('session.py','edition.py'))
wrap=bind(builder.wrap,session=session,TAG='+sentries-second-potion-order-v1',FILES=FILES)
runtime,geometry,SilentA20=compose(base,(wrap,))
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
