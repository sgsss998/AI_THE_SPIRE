from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import write,sha
from ..deep_state.natural.run import follow
from . import candidate,evidence
def forward(r):
    out=follow(r['seed'],-30,16,cap=1100,flavor=50,edition=candidate,explicit_actions=r['actions'],commit_choices=True)
    write(evidence.HERE/('END-'+str(r['seed'])+'.json'),out)
    print(r['seed'],len(out['actions']),out['reason'],out['end']['floor'],out['end'].get('hp'),flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(forward,evidence.read()))
