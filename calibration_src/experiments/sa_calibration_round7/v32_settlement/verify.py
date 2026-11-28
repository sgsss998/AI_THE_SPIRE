import gzip,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import read,write,sha
from ..deep_state.gremlin_leader.verify import at
from ..death_family.verify import step
from ..wall.verify import legal
from ..treasure_claims.verify import options
from ..event_results.session import relics,deck,TYPES
from ..event_results.verify import original_upgrades
from ..shop_range.audit import REL
from . import candidate,session
HERE=Path(__file__).resolve().parent;R7=HERE.parent
def inputs():
    fixed=next((R7/'regression').glob('e65583*/games.jsonl.gz'))
    for r in map(json.loads,gzip.open(fixed,'rt')):
        if r['reason']=='unsupported':yield 'fixed704',r
    for path in sorted((R7/'runs/discovery-300-v32').glob('shard-*.gz')):
        for r in map(json.loads,gzip.open(path,'rt')):
            if r['seed']==3535945554764495046:yield 'development300',r
    for f in ('natural/opening_portfolio/pandora-continue-72.json','city_parties/companions-9078348180724918909.json'):
        yield 'second_act',read(R7/'deep_state'/f)

def run(job):
    source,r=job
    def fresh():return at(candidate,r['seed'],r['actions'])
    e,s,f=fresh();v=f.state.vector
    print(source,r['seed'],f.page,legal(f),f.action_gaps,flush=True)
    if f.page=='EVENT_RESULT':
        assert not f.action_gaps and legal(f)==[110] and v[0]==19 and not any(v[17:22])
        mapped=step(s,f,110)
        assert mapped.state.vector[6]==5 and mapped.state.vector[:3]==v[:3]
        _,_,before=at(candidate,r['seed'],r['actions'][:-1]);u=before.state.vector
        ups=[(j,b,a) for j,(b,a) in enumerate(zip(deck(u),deck(v))) if b!=a]
        assert len(ups)==2 and (u[0],u[2971],v[0])==(10,20,19) and u[18]==session.FAIRY and v[18]==0
        truth=dict(seed=r['seed'],floor=int(v[3]),eligible=[i for i,(cid,up) in enumerate(deck(u)) if not up and TYPES[str(cid-1)] in ('ATTACK','SKILL','POWER')],passed=True,actual_upgraded=[x[0] for x in ups])
        original_upgrades([truth])
        return dict(source=source,seed=r['seed'],floor=v[3],steps=len(r['actions']),original_java_upgrades=truth['original_java_upgraded'],choice='Shining Light',bottle_slot=1,old_hp=u[:2],new_hp=v[:2],upgrades=ups,map=True)
    assert f.page=='COMBAT_REWARD' and not f.action_gaps and f.policy_mask==f.supported_actions
    opts=options(f);assert 2 in opts and 5 in opts
    rid=int(v[323+6*(opts[2]-110)]);initial=legal(f)
    paths=[[],[2],[5]]
    if 4 in opts:paths+=[[4],[2,4],[4,2],[5,4],[4,5]]
    paths += [[a,2] for a in initial if 105<=a<110]
    out=[]
    for seq in paths:
        e,s,f=fresh();branch=[]
        for k in [*seq,171]:
            w=f.state.vector;a=k if k>=105 else options(f)[k]
            f=step(s,f,a);u=f.state.vector
            if k==2:assert relics(u)==relics(w)+((rid,session.COUNTER[rid]),) and 5 not in options(f) and u[14]==0
            if k==5:assert relics(u)==relics(w) and u[14]==1 and 2 not in options(f)
            if k==4:assert u[2]==w[2]+w[323+6*(a-110)]
            if 105<=k<110:assert w[17+k-105] and u[17+k-105]==0
            if k==171:assert u[6]==5
            else:assert not f.action_gaps and f.policy_mask==f.supported_actions
            assert deck(u)==deck(w)
            branch.append(dict(action=a,kind=k,gold=u[2],relics=relics(u),sapphire=u[14],belt=u[17:22]))
        out.append(branch)
    return dict(source=source,seed=r['seed'],steps=len(r['actions']),floor=v[3],drop=REL[rid],initial=initial,routes=out)
def main():
    with ProcessPoolExecutor(3) as pool:rows=list(pool.map(run,inputs()))
    write(HERE/'RESULT.json',dict(source=sha(HERE/'session.py'),original=sha(HERE/'ORIGINAL.json'),rows=rows))
if __name__=='__main__':main()
