from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import write,sha
from ...event_results.session import deck,relics
from ...death_family.verify import to,step
from ...wall.verify import legal
from ..encounters.verify import menu
from .. import survey
from . import bottle_build
from .survey import HERE
ELITE,WOMAN=3585449878682330368,9140743939474068006
def run(task):
    seed,choices=task
    r=next(r for _,r in survey.cases() if r['seed']==seed)
    e,s,f=to(bottle_build,seed,r['actions'])
    before=f.state.vector;events=[]
    if seed==ELITE:assert f.page=='COMBAT_REWARD'
    for pick in choices:
        v=f.state.vector
        assert f.policy_mask==f.supported_actions and not f.action_gaps
        a=pick if isinstance(pick,int) else next(a for key,a in menu(f).items() if (key.startswith('relic') if pick=='bottle' else key==pick))
        x=v[322+6*(a-110):328+6*(a-110)] if 110<=a<170 else ()
        grid=f.page=='ELITE_BOTTLE_POWER'
        loc=int(v[2684+a-110]-203) if grid else None
        f=step(s,f,a);w=f.state.vector
        if grid:assert w[3117]==loc+1 and deck(w)==deck(v)
        if pick=='bottle':assert f.page=='ELITE_BOTTLE_POWER' and legal(f)==[110,111]
        if pick=='gold':assert w[2]==v[2]+x[1]
        if pick=='potion' or (seed==WOMAN and a in (110,111)):assert x[1] in w[17:19]
        if pick=='leave':assert w[6]==5
        events.append(dict(action=a,row=x,physical=loc,old=v[:24],page=f.page,bottle=w[3114:3118],after=w[:24]))
    return dict(seed=seed,prefix=len(r['actions']),initial=before[:26],path=events)
def cases():
    for name in (['bottle',110,'gold','leave'],['gold','bottle',111,'leave'],['show0','card2','bottle',110,'leave'],['leave']):yield ELITE,name
    for name in ([110,110,'leave'],[111,110,'leave'],[110,105,110,'leave'],[110,'leave'],[111,'leave'],['leave']):yield WOMAN,name
if __name__=='__main__':
    with ProcessPoolExecutor(3) as p:data=list(p.map(run,cases()))
    write(HERE/'LATER_LOOT.json',dict(code=sha(HERE/'elite_bottle.py'),menus=sha(HERE/'menus.py'),paths=data))
    print(len(data),sum(len(x['path']) for x in data))
