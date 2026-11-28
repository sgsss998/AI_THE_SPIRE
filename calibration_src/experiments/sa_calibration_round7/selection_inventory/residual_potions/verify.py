import json
from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..targeted_belt import verify as previous
from ..remaining_belt.verify import copy
from ..card_potions.verify import old
from . import candidate,session
from ...campaign import write
from ...triage import rows
from ...wall.verify import step,legal

at=_local_dependencies(previous.at,candidate=candidate)

def start(row,i,slot):
    e,s,f=at(row,i);old_cards=copy(e);v=f.state.vector
    assert 70+slot in legal(f);f=step(s,f,70+slot)
    assert copy(e)==old_cards and f.state.vector[17+slot]==0
    return e,s,f,v

def check(job):
    row,i,slot,name=job;e,s,f,v=start(row,i,slot);wire=int(v[17+slot]);out=dict(seed=row['seed'],index=i,slot=slot,potion=name)
    if name=='FRUIT_JUICE':
        bump=10 if session.single.BARK in v[32:112:2] else 5
        assert all(f.state.vector[j]==v[j]+bump for j in (0,1,898,899))
        assert not any(f.state.vector[-150:-100]);health=list(f.state.vector[:2]);f,inputs=previous.resolve(s,f)
        return dict(out,prior_hp=v[:2],immediate_hp=health,after_confirm=f.state.vector[:2],inputs=inputs)
    assert [w for w in f.state.vector[-150:-100] if w]==[wire*6];f,inputs=previous.resolve(s,f)
    e0,s0,f0=at(row,i);f0=step(s0,f0,105+slot);f0,_=previous.resolve(s0,f0);base=copy(e0);hand,pile,_=base
    if len(pile)<=1 or len(hand)==10:
        after=copy(e)
        if len(pile)==1 and len(hand)<10:
            assert after[0][-1][:2]==pile[0][:2] and after[0][-1][4]==min(pile[0][4],0) and not after[1]
        else:assert after==base
        return dict(out,mode='automatic',discard_before=pile,hand_after=after[0],inputs=inputs)
    assert f.page==session.single.PAGE and legal(f)==list(range(110,110+len(pile))),(row['seed'],i,f.page,legal(f),e._raw.choice_metadata['selection'])
    selected=[]
    for j,c in enumerate(pile):
        if j:
            e,s,f,_=start(row,i,slot);f,_=previous.resolve(s,f)
        assert copy(e)==base
        f=step(s,f,110+j);after=copy(e)
        assert after[0][:-1]==hand and after[0][-1][:4]==c[:4] and after[0][-1][4]==min(c[4],0)
        assert after[1]==pile[:j]+pile[j+1:]
        selected.append(dict(aid=110+j,instance=c[1],face=c[0],old_turn_cost=c[4],new_turn_cost=after[0][-1][4]))
    return dict(out,mode='physical_choices',discard_before=pile,choices=selected,inputs=inputs)

def main():
    sources={r['seed']:r for _,r in rows(old.survey.RUNS/'discovery-300-v34')};known=json.loads((session.HERE.parent/'BELT.json').read_text())
    jobs=[(sources[g['seed']],c['index'],j,n) for g in known['rows'] for c in g['cases'] for j,n in enumerate(c['belt']) if n in session.POTIONS]
    with ProcessPoolExecutor(3) as pool:cases=list(pool.map(check,jobs))
    write(session.HERE/'RESULT.json',dict(cases=cases));print(len(cases),sum(len(c.get('choices',[])) for c in cases))
if __name__=='__main__':main()
