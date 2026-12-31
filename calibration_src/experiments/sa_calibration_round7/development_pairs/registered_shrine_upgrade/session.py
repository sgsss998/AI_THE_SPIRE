"""Bind the original shrine upgrade to a deck position and allow the visible discard of Liquid Memories."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..event_deck_selection import session as cards
from ...shop_range.audit import POT

match=bind(cards.origin,EVENTS={(cards.grid.EVENT['UPGRADE_SHRINE'],0):('UPGRADE_SHRINE',3)})

def origin(e,f,a):
    matched=match(e,f,a)
    if matched and all(not w or POT.get(int(w))=='LIQUID_MEMORIES' for w in f.state.vector[17:22]):
        return matched

install_picker=bind(cards.install,origin=origin)
def install(e):
    if not getattr(e,'_physical_shrine_upgrades',False):
        install_picker(e)
        e._physical_shrine_upgrades=True
    return e

def project(f,e):
    return f
