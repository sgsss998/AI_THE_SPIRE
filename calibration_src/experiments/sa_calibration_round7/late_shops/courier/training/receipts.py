from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ....seven_runner import receipts as old
from ....deep_state.roster_offers import receipts as roster
from . import geometry

def note(b,a,n,i):
    shape=geometry.current()
    if a!=223 or geometry.tail(shape.version) is None:return roster.note(b,a,n,i)
    offset=geometry.smoke_offset(shape)
    ticks,after=b.state.vector[offset],n.state.vector[offset]
    if ticks<=0 or after!=0:raise ValueError('Courier source overlapped the escape clock')
    return dict(index=i,action=a,source=old.fingerprint(b).hex(),after=old.fingerprint(n).hex(),
                operation='wait_escape',ticks=ticks,next_ticks=after)
instrument=bind(old.instrument,note=note)

def smoke_frame(f):
    size=geometry.tail(f.action_version) or 0
    return replace(f,state=replace(f.state,vector=f.state.vector[:-size])) if size else f
