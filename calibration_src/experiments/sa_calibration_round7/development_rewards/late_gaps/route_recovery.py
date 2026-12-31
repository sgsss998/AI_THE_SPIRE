from concurrent.futures import ProcessPoolExecutor
import json
from experiments.sa_calibration_round6.reference import write,sha
from ...deep_state.gremlin_leader.verify import at
from ...grids.verify import step
from ...event_results.session import deck,relics
from ..encounters.verify import menu
from . import early_chests
from .keys_verify import SOURCE,HERE

def run(args):
    name,choices=args;r=json.loads((SOURCE/name).read_text());e,s,f=at(early_chests,r['seed'],r['actions'])
    start=menu(f);v=f.state.vector;steps=[]
    assert f.page=='COMBAT_REWARD' and f.policy_mask==f.supported_actions
    for op in choices+['leave']:
        b=f.state.vector;a=menu(f)[op];row=b[322+6*(a-110):328+6*(a-110)] if 110<=a<170 else ()
        f=step(s,f,a);w=f.state.vector
        if op in ('returned','gold'):assert w[2]==b[2]+row[1]
        if op.startswith('card'):assert deck(w)==deck(b)+((row[1],row[2]),)
        assert w[12:15]==v[12:15] and relics(w)==relics(v)
        steps.append(dict(action=a,name=op,raw=row,wallet=w[2],hp=w[0],deck=w[22],keys=w[12:15],page=f.page))
    return dict(seed=r['seed'],prefix=len(r['actions']),initial=start,steps=steps)
def specs():
    for name,boss in [('continued-5257878323317610457-140.json',True),('continued-7311000000000000021-145.json',False)]:
        for choices in ([],['gold'],['show0','back']):yield name,choices
        if not boss:
            for choices in (['returned','gold'],['gold','returned']):yield name,choices
        for j in range(3):yield name,(['gold'] if boss else ['returned','gold'])+['show0',f'card{j}']
if __name__=='__main__':
    with ProcessPoolExecutor(3) as p:data=list(p.map(run,specs()))
    write(HERE/'EARLY_REWARDS.json',dict(source=sha(HERE/'box_purses.py'),routes=data))
    print(len(data),sum(len(r['steps']) for r in data))
