from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_three_shapes import core_entry as builder
from ..registered_dagger_roster import integration
from . import session,source
TAG='+retained-split-boss-power-potion-v1'
FILES=('development_pairs/registered_split_boss_offer/edition.py','development_pairs/registered_split_boss_offer/session.py','combat_rewards/split_boss.py','nested_offers/session.py','combat_edges/residual/session.py','development_pairs/registered_boss_threshold/session.py','development_pairs/registered_slime_split_family/session.py')
_wrap=bind(builder.wrap,session=session,TAG=TAG,FILES=FILES)
def wrap(base):
    out=_wrap(base);out.parent_edition=base
    return out
runtime=wrap(source.base);parent_edition=source.base
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
geometry=integration.geometry_for(runtime,source.base.geometry)
SilentA20=integration.gym_for(runtime,source.base.SilentA20)
