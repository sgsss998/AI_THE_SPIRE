"""Extend the certified public geometry with the acid-offspring Horn proof."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_three_shapes import core_entry as builder
from ..registered_rewards_and_guardian.composition import compose
from ..registered_wing_and_split import edition as previous
from . import session
files=tuple('development_pairs/registered_acid_horn_followup/'+x for x in ('session.py','edition.py'))
wrap=bind(builder.wrap,session=session,TAG='+acid-offspring-checked-gremlin-horn-v1',FILES=files)
runtime,geometry,SilentA20=compose(previous.parent_geometry,previous.rules+(wrap,))
make_engine,make_session,interface_signature,checks=runtime.make_engine,runtime.make_session,runtime.interface_signature,runtime.checks
