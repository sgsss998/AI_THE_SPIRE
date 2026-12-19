"""Combine War Paint, boss-treasure entry income and the original Neow rare-card settlement."""
from . import verified_relics_and_panache_targets as previous
from .development_pairs.boss_reward_transition import candidate as boss
from .development_pairs.neow_rare_timing import candidate as rare
from .development_pairs.paint_inventory import session as paint
from .development_pairs.reward_cohort import candidate as owner
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind

paint_wrap=bind(owner.wrap,session=paint,TAG='+war-paint-physical-upgrade-slots-v1',
               SOURCES=('development_pairs/paint_inventory/session.py','development_pairs/paint_inventory/edition.py'))
edition=rare.wrap(boss.wrap(paint_wrap(previous)))
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
