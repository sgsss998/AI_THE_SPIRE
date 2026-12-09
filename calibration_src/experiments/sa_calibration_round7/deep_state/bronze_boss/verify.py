from pathlib import Path
from experiments.sa_calibration_round3.fresh.replay import model
from experiments.sa_calibration_round6.reference import read,write,sha
from ..gremlin_leader.verify import at,step
from ..natural.run import replay
from . import candidate,original
HERE=Path(__file__).resolve().parent


def run():
    source=HERE.parent/'natural/strong_beam/from30-w96.json'
    r=read(source);seed=r['seed'];line=r['actions']
    old_e,_,old=at(candidate.base,seed,line)
    old_model=model(old,old_e)
    assert not any(old.supported_actions) and len(old_model['enemies'])==3
    e,s,f=at(candidate,seed,line); before=model(f,e)
    assert before['enemies']==[['bronzeautomaton',320,320,0]]
    assert f.state.vector[1770]==1 and before['supported']==[0,1,2,3,6,14,15,70,105,170]
    f=step(s,f,14);h=model(f,e)
    assert h['enemies']==[['bronzeautomaton',311,320,0]]
    f=step(s,f,170);summoned=model(f,e)
    initial=summoned['enemies']; assert [r[0] for r in initial]==['bronzeorb','bronzeautomaton','bronzeorb']
    branches=[]
    for target in range(3):
        engine,session,f=at(candidate,seed,line+[14,170])
        before=model(f,engine);a=next(i for i in before['supported'] if 10+target*10<=i<20+target*10)
        after=model(step(session,f,a),engine)
        changes=[j for j in range(3) if before['enemies'][j][1:3]!=after['enemies'][j][1:3]]
        assert changes==[target]
        branches.append(dict(action=a,position=target,card=before['hand'][a%10],before=before['enemies'],after=after['enemies']))
    original.run()
    route=read(HERE/'route80.json');assert replay(route)
    write(HERE/'RESULT.json',dict(seed=seed,prefix=len(line),source_sha=sha(source),old_visible=old_model['enemies'],
        old_legal=old_model['supported'],new_visible=[['bronzeautomaton',320,320,0]],new_legal=[0,1,2,3,6,14,15,70,105,170],
        after_strike=h['enemies'],post_summon_order=initial,targets=branches,retail=read(HERE/'RETAIL.json'),
        original_start_to_loss=len(route['actions']),natural_end=route['end'],replay=True))
    print('Opening; two summons; physical strikes on all three; full normal route verified',flush=True)
if __name__=='__main__':run()
