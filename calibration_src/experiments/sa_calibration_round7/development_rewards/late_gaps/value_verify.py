from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import write,sha
from ...deep_state.gremlin_leader.verify import at
from ...event_results.session import deck,relics
from ...grids.verify import step
from ..encounters import survey
from ..encounters.verify import menu
from . import valued,value_receipts
from .survey import HERE
SEEDS=(5496876644454064683,4833377075675756001,5332023853847682523)

def run(task):
    r,path=task;e,s,f=at(valued,r['seed'],r['actions']);start=f.state.vector[:26];logs=[]
    for label in path+['leave']:
        assert f.policy_mask==f.supported_actions and not f.action_gaps,(r['seed'],f.page,label)
        a=menu(f)[label];v=f.state.vector
        row=v[322+6*(a-110):328+6*(a-110)] if 110<=a<170 else ()
        f=step(s,f,a);w=f.state.vector
        expected=0
        if label in ('returned','gold'):expected=row[1]
        if label.startswith('card'):
            assert deck(w)==deck(v)+((row[1],row[2]),)
            if value_receipts.CERAMIC in dict(relics(v)):expected=9
        if value_receipts.room.ECTO in dict(relics(v)):expected=0
        assert w[2]==v[2]+expected
        if label=='leave':assert w[6]==5
        logs.append(dict(label=label,action=a,row=row,cash=w[2],delta=expected,screen=f.page))
    return dict(seed=r['seed'],prefix=len(r['actions']),start=start,steps=logs)

def specs():
    for _,r in survey.cases():
        if r['seed'] not in SEEDS:continue
        paths=[[],['gold'],['show0','back']]+[['gold','show0','card'+str(i)] for i in range(3)]
        if r['seed']==SEEDS[2]:paths += [['returned','gold'],['gold','returned'],['returned','potion']]
        for labels in paths:yield r,labels
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:data=list(pool.map(run,specs()))
    write(HERE/'VALUES.json',dict(sources={p:sha(HERE/p) for p in ('purse_finish.cpp','value_receipts.py')},routes=data))
    print(len(data),sum(len(r['steps']) for r in data))
