from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...seven_runner import episode as parent
from ...double_split.coordinates import decode,encode
from ..reptomancer.session import REPTILE
from . import geometry

def wide(module):return geometry.describe(geometry.signature(module)).actions>193

def score(v,a):
    if v[1770] not in (6,7) or v[4:9]!=(3,20,9,1,4):return parent.score(v,a)
    off=geometry.current().extra_at
    rows=[v[993+i*52:1045+i*52] for i in range(5)]+[v[off:off+52],v[off+52:off+104]]
    if not any(z[0]==REPTILE for z in rows):return parent.score(v,a)
    if a>=223:return 0
    living=[i for i,z in enumerate(rows) if z[6]]
    if not 1<=len(living)<=5:raise ValueError('Reptomancer living target count')
    values=list(v);values[993:1253]=[x for i in living for x in rows[i]]+[0]*(52*(5-len(living)))
    address=decode(a)
    if address:
        if address.target not in living:raise ValueError('Scoring dead original dagger')
        a=encode(address.kind,address.item,living.index(address.target))
    return parent.old.survival_score(values,a)

standard=bind(parent.standard,survival_score=score)
select=bind(parent.select,standard=standard)
selection=bind(parent.selection,episode=SimpleNamespace(select=select))
run=bind(parent.run,select=selection)
proxy=SimpleNamespace(_run=run,trial=parent.old.trial,fingerprint=parent.old.fingerprint)
