"""The Power Potion on this campfire grid can be discarded and cannot be drunk."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...deep_state.smith_fear import session as smith
from ...grids.session import POTION

power_only=bind(smith.install,FEAR=POTION['POWER_POTION']+1)
def install(engine):
    if getattr(engine,'_campfire_power_potion_verified',False):return engine
    power_only(engine)
    engine._campfire_power_potion_verified=True
    return engine
def project(frame,engine):
    return frame
