from concurrent.futures import ProcessPoolExecutor
from itertools import permutations
from pathlib import Path
from .... import episode
from ....death_family.verify import deep,step,to
from ....oracles import physical
from ... import survey as disk
from .. import survey
from . import candidate,original,session
from silent_env.runtime import StaleFrameError

HERE=Path(__file__).resolve().parent
IDS={5000040:9,6000024:4,6000029:3}

def run_one(data):
    seed,indices=data;row=next(r for r in survey.rows() if r["seed"]==seed)
    e,s,f=to(candidate,seed,row["actions"])
    start=session.cards(e);public=f.state.vector;trace=[]
    assert deep.allowed(f)==list(range(110,110+IDS[seed]))
    def send(g,aid):
        h=step(s,g,aid)
        assert not physical.audit_frame(h) and not physical.audit_transition(g,aid,h)
        trace.append(dict(action=aid,page=h.page,step=h.engine_steps,legal=deep.allowed(h)))
        return h
    if seed==5000040:
        first,second=indices
        g=send(f,110+first)
        assert g.state.vector[28]==1 and g.state.vector[325+6*first]==1 and start==session.cards(e)
        try:step(s,f,110+first)
        except StaleFrameError:pass
        else:raise AssertionError("Obsolete first click accepted")
        h=send(g,110+first)
        assert h.state.vector==public and start==session.cards(e)
        g=send(h,110+first);h=send(g,110+second)
        after=session.cards(e);desired=tuple(start[1][i][1] for i in indices)
        assert tuple(x[1] for x in after[0][-2:])==desired and h.engine_steps==f.engine_steps+2
        return dict(seed=seed,row=indices,actual_instances=desired,spend=2,trace=trace)
    target,=indices
    # Pick and undo the first physical card; it returns at the right edge.
    g=send(f,110);h=send(g,179)
    order=list(range(1,IDS[seed]))+[0]
    assert h.state.vector[2684]==IDS[seed] and session.cards(e)==start
    # Replace a tentative selection. Use its signed rank to select the intended duplicate.
    other=next(i for i in order if i!=target)
    g=send(h,110+order.index(other));order.remove(other)
    h=send(g,110+order.index(target));order.remove(target);order.append(other)
    assert h.state.vector[2684+target]==-1 and session.cards(e)==start
    committed=send(h,172);after=session.cards(e)
    assert committed.engine_steps==f.engine_steps+1
    if seed==6000029:
        assert after[2][0][1]==start[0][target][1] and [c[1] for c in after[0]]==[start[0][i][1] for i in order]
    else:
        assert [c[1] for c in after[0]]==[start[0][i][1] for i in order+[target]]
        assert after[3][-1][0:3]==start[0][target][0:3] and after[4][-1]==3
        if committed.supported_actions[170]:
            next_turn=send(committed,170);new=session.cards(e)
            assert next_turn.state.vector[902]==committed.state.vector[902]+1
            assert not new[3] and not new[4]
            copied=[card for card in new[0] if card[1] not in {x[1] for group in start[:3] for x in group} and card[0:1]==start[0][target][0:1] and card[2]==start[0][target][2]]
            assert len(copied)==3,(seed,target,new,copied)
    return dict(seed=seed,row=indices,actual_instances=[start[0][target][1]],spend=1,trace=trace)

def verify():
    jobs=[(seed,idxs) for seed,n in IDS.items() for idxs in (permutations(range(n),2) if seed==5000040 else [(i,) for i in range(n)])]
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(run_one,jobs))
    ends={}
    for seed in (*IDS,1000019):
        r=episode.trial(seed,'fixed',cap=1200,runtime=candidate,verify_repeat=True)
        assert r["determinism"]["matched"]
        ends[str(seed)]={k:r[k] for k in ("reason","page","engine_floor","cause","determinism")}
    return dict(rows=rows,ends=ends,original=original.run())
if __name__=="__main__":
    report=verify();disk.write(HERE/"RESULT.json",report);print(len(report['rows']),report['ends'])
