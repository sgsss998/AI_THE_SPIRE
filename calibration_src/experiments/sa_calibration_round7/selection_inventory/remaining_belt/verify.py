"""Resolved card identities, draw order and enemy state for every affected physical potion in the archived set."""
from concurrent.futures import ProcessPoolExecutor
import json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from silent_env.observation import schema
from ..card_potions.session import extension as card_objects
from ..targeted_belt import verify as previous
from ..card_potions.verify import old
from . import session,candidate
from ...campaign import write
from ...triage import rows
from ...wall.verify import step,legal
from ...death_family.session import STATUS
at=_local_dependencies(previous.at,candidate=candidate)
RITUAL=next(b['offset']+i for b in schema()['base_blocks'] if b['name']=='player' for i,f in enumerate(b['fields']) if f['name']=='status_ritual')
SHIV=schema()['enums']['CardId']['SHIV']+1

def actors(f):
    return [dict(row,poison=int(f.state.vector[993+52*i+STATUS['POISON']])) for i,row in enumerate(previous.statuses(f))]

def copy(e):
    return card_objects().cards(e._source._env)

def branch(job):
    r,index,slot,name=job
    e,s,f=at(r,index);v=f.state.vector;wire=int(v[17+slot])
    ids=[i for i in legal(f) if 75<=i<100 and (i-75)%5==slot] if name in session.TARGETS else [70+slot]
    assert ids and all(i in legal(f) for i in ids)
    f=step(s,f,105+slot);f,_=previous.resolve(s,f);baseline=copy(e);baseactors=actors(f);baseritual=f.state.vector[RITUAL]
    bark=any(session.REL.get(int(w))=='SACRED_BARK' for w in v[32:112:2] if w);power=2 if bark else 1
    out=[]
    for aid in ids:
        e,s,g=at(r,index);prior=copy(e);g=step(s,g,aid);target=(aid-75)//5 if aid>=75 else -1
        assert copy(e)==prior and [n for n in g.state.vector[-150:-100] if n]==[wire*6+target+1]
        g,_=previous.resolve(s,g);after=copy(e);actual=actors(g);item=dict(action=aid,target=target)
        if name=='SWIFT_POTION':
            h,d,p=baseline;ah,ad,ap=after;n=min(3*power,10-len(h),len(d)+len(p))
            assert len(ah)==len(h)+n and ah[:len(h)]==h
            added=ah[len(h):]
            if n<=len(p):
                assert added==list(reversed(p[-n:])) if n else not added
                assert ad==d and ap==(p[:-n] if n else p)
            else:
                assert added[:len(p)]==list(reversed(p))
                assert {c[1] for c in added[len(p):]+ap}=={c[1] for c in d} and not ad
            item.update(drawn=added,reshuffle=n>len(p),old_hand=len(h),old_draw_pile=len(p))
        elif name=='CUNNING_POTION':
            old_ids={x[1] for pile in baseline for x in pile}
            added=[x for pile in after for x in pile if x[1] not in old_ids]
            assert len(added)==3*power and all(c[0]==SHIV and c[2]==1 for c in added)
            assert len({c[1] for c in added})==len(added) and len(after[0])==min(10,len(baseline[0])+len(added))
            item.update(shivs=added,old_hand=len(baseline[0]),after_hand=len(after[0]))
        elif name=='CULTIST_POTION':
            assert g.state.vector[RITUAL]==baseritual+power
            item.update(before=baseritual,after=g.state.vector[RITUAL])
        else:
            before=baseactors[target];want=[x.copy() for x in baseactors]
            if name=='POISON_POTION':
                if before['artifact']:want[target]['artifact']-=1
                else:want[target]['poison']+=6*power
                assert want==actual,(r['seed'],index,name,aid,want,actual)
            elif name=='FIRE_POTION':
                damage=20*power
                alive=max(0,before['hp']-max(0,damage-before['block']));remains=max(0,before['block']-damage)
                if actual:
                    assert actual[target]['hp']==alive and actual[target]['block']==remains
                    assert all(a==b for j,(a,b) in enumerate(zip(actual,baseactors)) if j!=target)
                else:assert alive==0 and all(z['hp']==0 or j==target for j,z in enumerate(baseactors)),(baseactors,actual)
            item.update(before=baseactors,after=actual,page=g.page)
        out.append(item)
    return dict(seed=r['seed'],index=index,slot=slot,potion=name,branches=out)

def main():
    known=json.loads((session.HERE.parent/'BELT.json').read_text())
    source={r['seed']:r for _,r in rows(old.survey.RUNS/'discovery-300-v34')}
    jobs=[(source[g['seed']],c['index'],i,n) for g in known['rows'] for c in g['cases'] for i,n in enumerate(c['belt']) if n in session.POTIONS]
    with ProcessPoolExecutor(3) as pool:cases=list(pool.map(branch,jobs))
    write(session.HERE/'RESULT.json',dict(games=len({c['seed'] for c in cases}),cases=cases,branches=sum(len(c['branches']) for c in cases)))
    print(len(cases),sum(len(c['branches']) for c in cases))
if __name__=='__main__':main()
