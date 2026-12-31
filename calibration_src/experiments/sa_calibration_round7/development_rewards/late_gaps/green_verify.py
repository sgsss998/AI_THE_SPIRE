from concurrent.futures import ProcessPoolExecutor
import json
from experiments.sa_calibration_round6.reference import sha,write
from ...grids.verify import step
from ...deep_state.gremlin_leader.verify import at
from ...event_results.session import deck,relics
from ..encounters.verify import menu
from . import early_ecto
from .keys_verify import SOURCE,HERE
def run(path):
    name=SOURCE/'green-after-f16.json';r=json.loads(name.read_text());e,s,f=at(early_ecto,r['seed'],r['actions'])
    logs=[]
    for action in path+['leave']:
        v=f.state.vector;assert not f.action_gaps and f.policy_mask==f.supported_actions
        a=menu(f)[action];row=v[322+6*(a-110):328+6*(a-110)] if 110<=a<170 else ()
        f=step(s,f,a);w=f.state.vector;assert w[0]==55 and w[2]==292 and w[12:15]==(0,1,1) and relics(w)==relics(v)
        if action=='gold':assert row[1]==12 and 'gold' not in menu(f)
        if action.startswith('card'):assert deck(w)==deck(v)+((row[1],row[2]),)
        if action=='leave':assert w[6]==5
        logs.append(dict(action=a,asset=row,choice=action,keys=w[12:15],gold=w[2],deck=w[22]))
    return dict(seed=r['seed'],prefix=len(r['actions']),steps=logs)
if __name__=='__main__':
    paths=[[],['gold'],['show0','back']]+[['gold','show0','card'+str(j)] for j in range(3)]
    with ProcessPoolExecutor(3) as p:data=list(p.map(run,paths))
    write(HERE/'GREEN_ECTO.json',dict(code=sha(HERE/'box_ecto.py'),source=sha(SOURCE/'green-after-f16.json'),routes=data))
    print(len(data),sum(len(r['steps']) for r in data))
