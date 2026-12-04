from types import SimpleNamespace
import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_ordinary_lethal import paired as direct
from ..registered_chests_and_transforms import edition as base
from . import original
from .fields import HERE
NATIVE=dict(direct.NATIVE,SPIKER='Spiker',EXPLODER='Exploder',SHIELD_GREMLIN='GremlinTsundere')
def norm(k):
    n=direct.norm(k)
    return {'INTANGIBLEPLAYER':'INTANGIBLE','WRAITHFORMV2':'WRAITHFORM','SPORECLOUD':'SPORECLOUD'}.get(n,n)
compare=bind(direct.prior.old.compare,NATIVE=NATIVE,norm=norm,session=SimpleNamespace(**dict(vars(direct.prior.old.session),IDS=direct.prior.ids)))
def run(i):
    db=original.direct.survey.d;native=db.read(HERE/f'ORIGINAL_{i}_present.json');lookup={};rows=[]
    c,a=direct.inputs(i);e,s,f=direct.prior.replay(base,c['job'],a[:-1])
    for j,r in enumerate(native['rows']):
        if j:f=direct.prior.step(s,f,a[-1])
        dif,rights=compare(e,f,r,lookup,j==0)
        rows.append(dict(step=f.engine_steps,menu=rights,differences=dif))
    db.write(HERE/f'BASELINE_{i}.json',dict(index=i,original=db.sha(HERE/f'ORIGINAL_{i}_present.json'),signature=base.interface_signature().state_sha256,rows=rows))
    print(i,[(x['step'],list(x['differences'])) for x in rows],flush=True)
if __name__=='__main__':
    for x in sys.argv[1:]:run(int(x))
