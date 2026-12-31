from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as factory
from ..registered_dagger_roster import integration
from . import session,source
FILES=('development_pairs/registered_event_result_choices/session.py','development_pairs/registered_event_result_choices/edition.py','event_results/session.py','event_leave/session.py','shop_range/followup/effects.py','deep_events/wheel_relics/session.py')
base_wrap=bind(factory.wrap,session=session,TAG='+fish-box-goop-event-results-v1',FILES=FILES)
def wrap(base):
    model=base_wrap(base);model.parent_edition=base;return model
runtime=wrap(source.parent);parent_edition=source.parent
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
geometry=integration.geometry_for(runtime,source.parent.geometry)
SilentA20=integration.gym_for(runtime,source.parent.SilentA20)
