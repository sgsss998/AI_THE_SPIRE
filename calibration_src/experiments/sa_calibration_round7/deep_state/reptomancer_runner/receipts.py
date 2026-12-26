from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...seven_runner import receipts as parent
from . import geometry
from ..reptomancer.session import REPTILE

def note(before,a,after,index):
    v=before.state.vector
    if v[1770]!=6 or v[4:9]!=(3,20,9,1,4) or not 193<=a<223:return parent.note(before,a,after,index)
    shape=geometry.current();addr=parent.decode(a)
    slot=shape.extra_at+52*(addr.target-5)
    if not shape.seven or addr.target!=5 or not v[slot+6] or v[slot+1]<=0 or not any(v[993+52*i]==REPTILE for i in range(5)):
        raise ValueError('Six-position encounter cannot target this object')
    return dict(index=index,action=a,source=parent.fingerprint(before).hex(),after=parent.fingerprint(after).hex(),
                operation=addr.kind,target=addr.target,item=addr.item,actor=list(v[slot:slot+7]))

instrument=bind(parent.instrument,note=note)
