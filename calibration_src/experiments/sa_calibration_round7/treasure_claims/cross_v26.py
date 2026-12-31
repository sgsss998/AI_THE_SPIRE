import gzip,json
from experiments.sa_calibration_round6.reference import write
from .. import grid_and_treasure
from ..death_family.verify import to,step
from ..event_results.session import relics
from ..wall.verify import legal
from .sources import HERE
from .verify import options

def run():
    p=HERE.parent/'regression/88ab5bb0b287ec262da3d21b50e49d8b7491dfb2dc226210ce355ddb93c749db/games.jsonl.gz'
    r=next(x for x in map(json.loads,gzip.open(p,'rt')) if x['seed']==1000019)
    result=[]
    for order in ((4,2),(5,4),()):
        e,s,f=to(grid_and_treasure,r['seed'],r['actions']);before=f.state.vector;trace=[(f.page,legal(f))]
        for k in (*order,171):
            a=options(f)[k] if k!=171 else 171
            assert not f.action_gaps and f.policy_mask==f.supported_actions
            f=step(s,f,a);trace.append((f.page,legal(f)))
        v=f.state.vector;assert v[6]==5 and v[2]==before[2]+(23 if 4 in order else 0)
        assert v[14]==int(5 in order) and (relics(v)==relics(before)+((172,1),) if 2 in order else relics(v)==relics(before))
        result.append(dict(order=order,trace=trace,gold=v[2],blue_key=v[14],relics=relics(v)))
    return dict(seed=r['seed'],prefix=len(r['actions']),signature=grid_and_treasure.interface_signature().state_sha256,branches=result)
if __name__=='__main__':write(HERE/'CROSS_V26.json',run())
