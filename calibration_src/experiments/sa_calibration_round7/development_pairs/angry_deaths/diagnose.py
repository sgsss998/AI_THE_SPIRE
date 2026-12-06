from .baseline import HERE,campaign,inputs,cohort,current
from . import edition,session
from ..following_combat.capture import replay,step
from ...wall.verify import legal
from ...death_family import session as battle
from ..death_causes.blast import counter

def one(i):
    row=campaign.read(cohort.HERE/'cases'/f'{i}.json');e,s,f=replay(edition,row['job'],row['prefix'][:-1])
    raw=e._raw;a=row['prefix'][-1];move=next(b.simulator_id for b in raw.bindings if b.policy_id==a)
    env=e._source._env;registered=row['last_before']['rows']['rows'];expected=row['last_after']['rows']['rows'];old=env.clone()
    hits=[]
    for j,(m,n) in enumerate(zip(registered,expected)):
        if m['id']!='MAD_GREMLIN' or not m['hp'] or n['hp']:continue
        test=old.clone();h=session.observer().trace(test,move,j);ref=old.clone();assert ref.step(move)
        hits.append(dict(slot=j,trace=h,strength=session.correction(h),same=tuple(ref.observe())==tuple(test.observe()) and counter().same_streams(ref,test)))
    nf=step(s,f,a)
    out=dict(index=i,seed=row['seed'],card=row['played'],action=a,physical_move=move,hits=hits,public=legal(nf),gap=nf.action_gaps,
             rows=[list(z) for z in battle.r3.ordinary.rows(nf.state.vector) if z[0]])
    campaign.write(HERE/'diagnostics'/f'{i}.json',out)
    print(i,len(out['public']),[(h['slot'],len(h['trace']),h['strength'],h['same']) for h in hits],nf.action_gaps,flush=True)
if __name__=='__main__':
    import sys
    (HERE/'diagnostics').mkdir(exist_ok=True)
    for i in (map(int,sys.argv[1:]) if len(sys.argv)>1 else [x['index'] for x in inputs()]):one(i)
