"""Expose ordinary Blacksmith upgrade positions where the engine supplies a matching full deck grid."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..event_deck_selection import session as cards

forge_offer=bind(cards.origin,EVENTS={(cards.grid.EVENT['OMINOUS_FORGE'],0):('OMINOUS_FORGE',3)})

def origin(engine,frame,action):
    matched=forge_offer(engine,frame,action)
    if matched and not any(frame.state.vector[17:22]):
        return matched

install_picker=bind(cards.install,origin=origin)

def install(engine):
    if not getattr(engine,'_ordinary_forge_upgrade',False):
        install_picker(engine)
        engine._ordinary_forge_upgrade=True
    return engine

def project(frame,engine):
    return frame
