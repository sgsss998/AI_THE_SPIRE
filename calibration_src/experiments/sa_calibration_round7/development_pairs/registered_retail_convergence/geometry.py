"""Keep the old action coordinates and reject any edition with a different observer chain."""
from contextlib import contextmanager
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_timer_runtime import geometry as prior
from ..natural_act_four.corpse_observation import candidate as corpses
from . import edition

def parent_of(module):
    if module is not edition or module.interface_signature()!=corpses.wrap(module.countdown).interface_signature():
        raise ValueError('Unexpected retail convergence edition')
    expected = prior.timer.wrap(prior.darkling.wrap(module.calibrated)).interface_signature()
    if expected != module.countdown.interface_signature():
        raise ValueError('Unexpected timer or Darkling parent')
    return module.calibrated

for_runtime = contextmanager(bind(prior.for_runtime.__wrapped__, parent_of=parent_of))
describe,using,tail = prior.describe,prior.using,prior.tail
current,signature,smoke_offset = prior.current,prior.signature,prior.smoke_offset
