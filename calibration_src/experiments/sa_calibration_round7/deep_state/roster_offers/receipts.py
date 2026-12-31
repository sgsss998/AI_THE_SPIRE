from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...seven_runner import receipts as base
from ..reptomancer_runner import geometry,receipts as parent
from ..reptomancer_seven.audit import snake,bodies
from ...double_split.coordinates import decode

def note(before,aid,after,index):
    receipt=parent.note(before,aid,after,index)
    start=geometry.current().extra_at
    if start is not None and decode(aid) and snake(before,start):
        n=int(before.state.vector[1770])
        receipt['encounter']='reptomancer'
        receipt['original_bodies']=[list(r[:7]) for r in bodies(before,start)[:n]]
    return receipt
instrument=bind(base.instrument,note=note)
