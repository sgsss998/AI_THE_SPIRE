"""Silent ordinary payment and ownership of the permanent Prismatic Shard."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import session as store
from ..mixed_relics import session as items
PRISM=store.stock.relic_id('PRISMATIC_SHARD')
settlement=bind(items.settled,VALUES={PRISM:0})
install=bind(store.install,PASSIVE={PRISM},settlement=settlement,OP='r7_shop_prism_non_defect')
