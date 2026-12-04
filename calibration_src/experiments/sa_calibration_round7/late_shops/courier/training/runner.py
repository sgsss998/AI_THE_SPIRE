"""Use a signed wide runner while preserving the per-episode replay inputs and physical offsets."""
from dataclasses import replace
from types import SimpleNamespace
from functools import lru_cache
from ....seven_runner import episode
from . import geometry,receipts
from .... import episode as base
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind

def run(seed,strategy,cap,runtime,checks,*,run_source=episode.run,engine_config=None):
    configuration=dict(engine_config or {});sessions=[]
    def make_session(engine):
        s=runtime.make_session(engine);sessions[:]=[s];return s
    bridge=SimpleNamespace(__name__=runtime.__name__,__file__=runtime.__file__,interface_signature=runtime.interface_signature,make_engine=lambda:runtime.make_engine(**configuration),make_session=make_session)
    parent=geometry.describe(runtime.courier_parent_signature());candidate=runtime.interface_signature()
    if candidate.actions!=parent.actions or candidate.observation_dimension!=parent.width+runtime.courier_extra:raise ValueError('Inconsistent Courier signature')
    with geometry.using(candidate):row,trace=receipts.instrument(run_source)(seed,strategy,cap,bridge,checks)
    if len(sessions)!=1:raise ValueError('Runner must own exactly one episode')
    row['process_rng']=sessions[0].process_record()
    return row,trace

def trial(seed,strategy,cap=2000,*,runtime,engine_config=None,verify_repeat=True):
    results=[]
    def tracked(seed,strategy,cap,runtime,checks):
        row,trace=run(seed,strategy,cap,runtime,checks,engine_config=engine_config);results.append(row['process_rng']);return row,trace
    wrapped=bind(base.trial,_run=tracked,edition_checks=lambda runtime:runtime.checks)
    row=wrapped(seed,strategy,cap,runtime=runtime,verify_repeat=verify_repeat)
    if verify_repeat and results[0]!=results[1]:raise ValueError('Process RNG ledger differed on repeated run')
    return row
