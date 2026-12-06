"""Use public v76 decisions and policy with the registered wider observation and unchanged physical offsets."""
from importlib import import_module
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .....late_shops.courier.training import campaign as original,receipts as old_receipts, fixed704 as fixed
from .....seven_runner import receipts as original_receipts
from . import geometry

note=bind(old_receipts.note,geometry=geometry)
instrument=bind(original_receipts.instrument,note=note,geometry=geometry)

def checked_plays(seed,style,cap,module,checks,engine_config,policy):
    owners=[]
    def make_session(engine):
        s=module.make_session(engine);owners.append(s);return s
    bridge=SimpleNamespace(__name__=module.__name__,__file__=module.__file__,interface_signature=module.interface_signature,
                           make_engine=lambda:module.make_engine(**engine_config),make_session=make_session)
    with geometry.for_runtime(module),geometry.using(module.interface_signature()):
        row,trace=instrument(policy)(seed,style,cap,bridge,checks)
    if len(owners)!=1:raise ValueError('Expected a unique registered process')
    row['process_rng']=owners[0].process_record()
    return row,trace

trial=bind(original.trial,checked_plays=checked_plays)
transcript=bind(original.transcript,trial=trial)

def worker(work,edition,cap):
    from . import compare
    native_actions=bind(original.witnessed.native_actions,compare=compare)
    with geometry.for_runtime(import_module(edition)):
        return bind(original.worker,geometry=geometry,trial=trial,transcript=transcript,native_actions=native_actions)(work,edition,cap)

fixed_once=bind(fixed.once,geometry=geometry)
_fixed_play=bind(fixed.play,once=fixed_once)

def fixed_play(task):
    with geometry.for_runtime(import_module(task[0])):
        return _fixed_play(task)
