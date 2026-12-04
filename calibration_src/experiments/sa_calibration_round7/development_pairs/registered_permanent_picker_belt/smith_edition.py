from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as factory
from . import source,smith
from types import SimpleNamespace
FILES=('development_pairs/registered_permanent_picker_belt/smith.py','development_pairs/registered_permanent_picker_belt/smith_edition.py','development_pairs/registered_bandit_mask_loot/core_entry.py','development_pairs/campfire_inventory/session.py')
rule=SimpleNamespace(install=smith.install,project=lambda f,e:f)
wrap0=bind(factory.wrap,session=rule,TAG='+checked-campfire-combat-potions-v1',FILES=FILES)
def wrap(base):
    result=wrap0(base);result.parent_edition=base;return result
runtime=wrap(source.parent)
parent_edition=source.parent
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
