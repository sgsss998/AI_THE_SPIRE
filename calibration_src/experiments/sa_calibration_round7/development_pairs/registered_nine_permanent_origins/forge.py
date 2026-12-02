"""Accursed Blacksmith's permanent upgrade keeps ordinary combat-only potions available for discarding."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..event_deck_selection import session as cards
from ..registered_forge_upgrade.session import forge_offer
from ...shop_range.audit import POT

def origin(e,f,a):
    found=forge_offer(e,f,a)
    if not found:return None
    belt=tuple(POT.get(n) for n in f.state.vector[17:22] if n)
    if belt and all(n in ('FIRE_POTION','ESSENCE_OF_STEEL') for n in belt):return found

_install=bind(cards.install,origin=origin)
def install(e):
    if not getattr(e,'_belted_blacksmith',False):
        _install(e);e._belted_blacksmith=True
    return e

def project(f,e):return f
