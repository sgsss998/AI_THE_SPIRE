from pathlib import Path
from collections import Counter
from tempfile import TemporaryDirectory
from ... import boss_passage as v16
from ..natural.run import HERE as NATURAL,follow,replay
from ...grids.verify import step
from experiments.sa_calibration_round6.reference import read,write,sha
from experiments.sa_calibration_round3.fresh.replay import model
from . import candidate

HERE=Path(__file__).resolve().parent
def route(original):
    source=read(NATURAL/original)
    e=v16.make_engine();s=v16.make_session(e);f=s.reset(source['seed'],ascension=20,final_act=True)
    line=[]
    for a in source['actions']:
        if f.page=='BOSS_CHEST_ROOM':
            f=step(s,f,110);line.append(110)
        f=step(s,f,a);line.append(a)
    return source,line,f

def at(edition,seed,line):
    e=edition.make_engine();s=edition.make_session(e);f=s.reset(seed,ascension=20,final_act=True)
    for a in line:f=step(s,f,a)
    return e,s,f

def targets(line,seed):
    initial=None;branches=[]
    for target in (0,1,2):
        e,s,f=at(candidate,seed,line)
        v=f.state.vector;m=model(f,e);initial=m['enemies']
        slot=next(i for i in range(len(m['hand'])) if m['hand'][i][0]=='Strike_G')
        action=10+10*target+slot;before=[q[1] for q in initial];after=step(s,f,action);w=model(after,e)
        changes=[j for j,(old,n) in enumerate(zip(before,[q[1] for q in w['enemies']])) if old!=n]
        assert changes==[target],(changes,target)
        branches.append(dict(target=target,policy_action=action,physical_kernel_slot=target+1,damage=before[target]-w['enemies'][target][1],after_enemies=w['enemies']))
    return initial,branches

def run():
    src,line,old=route('candidate-second-50-12.json');seed=src['seed']
    assert not any(old.supported_actions) and len(line)==298 and old.state.vector[3]==23
    e,s,f=at(candidate,seed,line)
    new=[i for i,b in enumerate(f.supported_actions) if b]
    assert f.state.vector[1770]==3 and old.state.vector[1770]==4 and len(new)==17
    assert [s.from_storage(i) for i in (21,30,40)]==[None,20,30]
    original,alternatives=targets(line,seed)
    assert [m[0] for m in original]==['gremlinthief','gremlinthief','gremlinleader']
    record=follow(seed,-60,0,cap=1500,flavor=34,edition=candidate,explicit_actions=line)
    record['independent_replay']=replay(record)
    write(HERE/'NATURAL.json',record)
    write(HERE/'RESULT.json',dict(base_signature=v16.interface_signature().metadata(),source=src['edition'],source_sha=sha(NATURAL/'candidate-second-50-12.json'),
           prior_actions=line,raw_to_original_positions=[1,2,3],old_length=4,corrected=original,legal=new,
           target_branches=alternatives,continuation=dict(highest=record['peak'],actions=len(record['actions']),end=record['end'],replay=record['independent_replay'])))
    print(new,alternatives,record['peak'],record['end']['scene'],record['end']['gaps'])
if __name__=='__main__':run()
