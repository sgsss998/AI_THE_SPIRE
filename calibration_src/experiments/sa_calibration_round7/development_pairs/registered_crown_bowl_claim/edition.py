"""Single-card Singing Bowl pickup on the signed Dot candidate."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_dot81_three_fixes import edition as previous
from ..registered_rewards_and_guardian.composition import compose
from . import session
from pathlib import Path
HERE=Path(__file__).resolve().parent
FILES=tuple('development_pairs/registered_crown_bowl_claim/'+n for n in ('edition.py','session.py'))+(
    'development_pairs/discovery_mechanics/elite_bowl.py','elite_claims/session.py')
wrap=bind(builder.wrap,session=session,TAG='+single-crown-bowl-claim-v1',FILES=FILES)
runtime,geometry,SilentA20=compose(previous.baseline.parent_geometry,previous.rules+(wrap,))
make_engine,make_session,interface_signature,checks=runtime.make_engine,runtime.make_session,runtime.interface_signature,runtime.checks
