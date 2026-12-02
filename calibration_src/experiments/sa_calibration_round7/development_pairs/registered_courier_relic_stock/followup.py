"""Reuse the observed colorless sale after a verified purchase of Spoon, Pear or Twisted Funnel."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_shop_frontiers import session as colorless
from ..registered_bandit_mask_loot import core_entry
from . import session

NEW=frozenset(map(session.instant.K,('STRANGE_SPOON','PEAR','TWISTED_FUNNEL')))
expanded=bind(colorless.expected,HELD=colorless.HELD|NEW)

def expected(src,v,slot,tracker):
    additions=set(dict(session.store.stock.relics(v))) & NEW
    recorded=tracker.record.get('courier_relic_sales',[]) if tracker.record else []
    if len(additions)!=1 or not any(x['item'] in additions for x in recorded):return None
    return expanded(src,v,slot,tracker)

def install(engine):
    if getattr(engine,'_colorless_after_courier_relic',False):return engine
    scope=SimpleNamespace(_source=engine._source,_inner=engine._inner,_courier_reward_process=engine._courier_reward_process)
    bind(colorless.install,expected=expected)(scope)
    engine._colorless_after_courier_relic=True
    return engine

project=colorless.project
FILES=tuple('development_pairs/registered_courier_relic_stock/'+name for name in ('followup.py','session.py','rules.py','purchase.cpp'))
wrap=bind(core_entry.wrap,session=SimpleNamespace(install=install,project=project),TAG='+courier-relic-following-colorless-v1',FILES=FILES)
