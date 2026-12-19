from concurrent.futures import ProcessPoolExecutor
import json
from experiments.sa_calibration_round6.reference import write,sha
from ...deep_state.gremlin_leader.verify import at
from ...grids.verify import step
from ...event_results.session import deck,relics
from ..encounters.verify import menu
from . import keys_build
from .survey import HERE
SOURCE=HERE.parent.parent/'deep_state/endgame_search/early_keys'
GREEN,WHEEL=7311000000000000021,5257878323317610457
def run(args):
    seed,actions=args
    r=json.loads((SOURCE/(str(seed)+'.json')).read_text())
    e,s,f=at(keys_build,seed,r['actions']);v=f.state.vector;initial=menu(f)
    result=[]
    for label in actions+['leave']:
        a=menu(f)[label];b=f.state.vector;assert not f.action_gaps and f.policy_mask==f.supported_actions
        x=b[322+6*(a-110):328+6*(a-110)] if 110<=a<170 else None
        f=step(s,f,a);w=f.state.vector
        if label=='key':assert not b[13] and w[13]==1 and b[14]==w[14] and relics(b)==relics(w)
        if label=='relic53':assert relics(w)==relics(b)+((53,1),) and w[13]==b[13]
        if label=='potion':
            if seed==GREEN:assert w[17]==5
            else:assert w[17:22]==b[17:22] and 'potion' not in menu(f)
        if label=='gold':assert w[2]==b[2]+x[1]
        if label.startswith('card'):assert deck(w)==deck(b)+((x[1],x[2]),)
        if label=='leave':assert w[6]==5
        result.append(dict(label=label,action=a,row=x,keys=w[12:15],wallet=w[2],belt=w[17:22],deck=w[22]))
    return dict(seed=seed,prefix=len(r['actions']),initial=initial,steps=result)
def cases():
    for seed in (GREEN,WHEEL):
        for pre in ([],['gold'],['potion'],(['key','relic53'] if seed==GREEN else ['show1','back']),(['relic53','key'] if seed==GREEN else ['show0','back'])):
            yield seed,pre
        for j in range(3):
            if seed==GREEN:yield seed,['key','gold','relic53','potion','show0','card'+str(j)]
            else:
                for bundle in ('show1','show0'):yield seed,['gold','potion',bundle,'card'+str(j),'show0','card'+str((j+1)%3)]
if __name__=='__main__':
    with ProcessPoolExecutor(3) as p:rows=list(p.map(run,cases()))
    write(HERE/'KEY_ROUTES.json',dict(code=sha(HERE/'keys.py'),independent_primitive=sha(SOURCE/'PHYSICAL_REWARDS.json'),routes=rows))
    print(len(rows),sum(len(r['steps']) for r in rows))
