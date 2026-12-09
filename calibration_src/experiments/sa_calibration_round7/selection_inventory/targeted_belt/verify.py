"""Execute every target in each affected original hand, with paired physical drops."""
import json
from concurrent.futures import ProcessPoolExecutor
from . import candidate,session
from ..card_potions.verify import old
from ...campaign import write
from ...triage import rows
from ...wall.verify import step,legal
from ...death_family.session import STATUS

def at(row,index):
    e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(row['seed'])
    for a in row['actions'][:index]:f=step(s,f,a)
    return e,s,f

def resolve(s,f):
    seq=[]
    while 172 not in legal(f):
        assert 110 in legal(f) and len(seq)<10;f=step(s,f,110);seq.append(110)
    return step(s,f,172),seq+[172]

def statuses(f):
    v=f.state.vector
    return [dict(id=int(v[p]),hp=int(v[p+1]),block=int(v[p+3]),weak=int(v[p+STATUS['WEAK']]),vulnerable=int(v[p+STATUS['VULNERABLE']]),artifact=int(v[p+STATUS['ARTIFACT']]))
            for i in range(5) if v[p:=993+52*i]]

def check(job):
    row,index,slot,name=job;e,s,f=at(row,index);v=f.state.vector;wire=int(v[17+slot])
    targets=[(i-75)//5 for i in legal(f) if 75<=i<100 and (i-75)%5==slot]
    expected=[i for i in range(5) if v[993+52*i+6] and v[993+52*i]>0]
    assert targets==expected and targets and 70+slot not in legal(f),(row['seed'],index,slot,targets,expected)
    f=step(s,f,105+slot);f,transition=resolve(s,f);baseline=statuses(f)
    branches=[]
    for target in targets:
        e,s,g=at(row,index);before=g.state.vector;physical=statuses(g)
        g=step(s,g,75+slot+5*target);queue=[x for x in g.state.vector[-150:-100] if x]
        assert g.state.vector[17+slot]==0 and statuses(g)==physical and queue==[6*wire+1+target]
        g,actions=resolve(s,g);assert transition==actions
        actual=statuses(g);want=[a.copy() for a in baseline]
        bark=any(session.REL.get(int(w))=='SACRED_BARK' for w in before[32:112:2] if w)
        if want[target]['artifact']:want[target]['artifact']-=1
        else:want[target]['weak' if name=='WEAK_POTION' else 'vulnerable']+=3*(1+int(bark))
        assert actual==want,(row['seed'],index,name,target,baseline,actual)
        branches.append(dict(target=target,action=75+slot+5*target,pending=queue,after=actual))
    return dict(seed=row['seed'],index=index,physical_slot=slot,potion=name,actual_target_rows=targets,
                prior_belt=before[17:19],discarded=baseline,confirm_sequence=transition,branches=branches)

def main():
    k=json.loads((session.HERE.parent/'BELT.json').read_text())
    source={r['seed']:r for _,r in rows(old.survey.RUNS/'discovery-300-v34')}
    jobs=[(source[game['seed']],case['index'],slot,name) for game in k['rows'] for case in game['cases'] for slot,name in enumerate(case['belt']) if name in session.POTIONS]
    with ProcessPoolExecutor(3) as pool:cases=list(pool.map(check,jobs))
    write(session.HERE/'RESULT.json',dict(cases=cases,decisions=len(cases),branches=sum(len(x['branches']) for x in cases),games=len({x['seed'] for x in cases})))
    print(len(cases),sum(len(x['branches']) for x in cases))
if __name__=='__main__':main()
