from concurrent.futures import ProcessPoolExecutor
from ..death_family.verify import to,step
from ..wall.verify import legal
from ..treasure_claims.verify import options
from . import extended,discover,survey,pickups,lightning,session as rule
from experiments.sa_calibration_round6.reference import write,read
from silent_env.runtime import StaleFrameError

def run(job):
    path,r=job
    def fresh():return to(extended,r['seed'],r['actions'])
    e,s,f=fresh()
    if f.page!='COMBAT_REWARD' or not isinstance(e._inner.delegate._reward,rule.Elite):return dict(seed=r['seed'],resolved=False,page=f.page)
    before=f.state.vector;item=int(before[323+6*(options(f)[2]-110)]);paths=[[171],['r',171],[15,177,'r',171],['r',15,'c',171],[15,'c','r',171]]
    if item==lightning.LIGHTNING:
        f=step(s,f,options(f)[2]);n=len([a for a in legal(f) if 110<=a<170]);paths=[[171]]+[['r',a,171] for a in range(110,110+n)]+[[15,'c','r',110,171]]
    out=[]
    for seq in paths:
        e,s,f=fresh();trace=[]
        for k in seq:
            v=f.state.vector;old=f
            a=(options(f)[2] if k=='r' else 110 if k=='c' else options(f)[15] if k==15 else k)
            frame=step(s,f,a);w=frame.state.vector
            try:s.step(a,frame_id=old.frame_id,action_version=old.action_version)
            except StaleFrameError:pass
            else:raise AssertionError('Expired input succeeded')
            if k=='r':
                cc=0 if item==lightning.LIGHTNING else pickups.counter(v,item)
                assert rule.game.relics(w)==rule.game.relics(v)+((item,cc),)
            if f.page==lightning.PAGE and 110<=a<170:assert w[3114:3118]==(2,0,int(v[2684+a-110])-202,0)
            if k=='c':
                card=tuple(map(int,v[323:325]));assert rule.game.deck(w)==rule.game.deck(v)+(card,)
                assert w[2]==v[2]+9*int(pickups.FISH in dict(rule.game.relics(v)))
            trace.append(dict(action=a,page=f.page,complete=f.policy_mask is not None and not f.action_gaps,
                    gold=w[2],hp=w[:2],belt=w[16:22],charges=rule.game.relics(w),bottled=w[3114:3118],
                    upgrades=[i for i,(x,y) in enumerate(zip(rule.game.deck(v),rule.game.deck(w))) if x!=y]))
            f=frame
        assert f.state.vector[6]==5
        out.append(trace)
    return dict(seed=r['seed'],source=path,resolved=True,item=survey.REL[item],routes=out)
if __name__=='__main__':
    selected={r['seed'] for r in read(survey.HERE/'DEVELOPMENT.json')['rows']}|{r['seed'] for r in read(survey.HERE/'SURVEY.json')}
    rows={r[1]['seed']:r for r in [*discover.additional(),*survey.records()] if r[1]['seed'] in selected}
    with ProcessPoolExecutor(3) as pool:result=list(pool.map(run,rows.values()))
    write(survey.HERE/'EXTRA_RESULTS.json',result)
    print(len(result),sum(r['resolved'] for r in result),[(r['seed'],r['page']) for r in result if not r['resolved']])
