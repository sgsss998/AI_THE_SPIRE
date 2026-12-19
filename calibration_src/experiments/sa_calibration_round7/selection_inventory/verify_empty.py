"""Replay all v34 flagged menus and every physical Setup replacement off representative prior paths."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
from . import candidate,survey
from ..campaign import write
from ..triage import rows
from ..wall.verify import step,legal
from experiments.policy_setup_confirmation.verify import native_points,native_modal_ids
from experiments.hand_binding_v3.hand_binding import Layout
HERE=Path(__file__).resolve().parent

def open_at(seed,sequence):
    e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(seed)
    for aid in sequence:f=step(s,f,aid)
    return e,s,f

def table(f,n):
    return Layout.from_ranks(tuple(int(k) for k in f.state.vector[2684:2684+n]))

def review(pair):
    r,flagged=pair;seq=r['actions'];seed=r['seed']
    e,s,f=open_at(seed,()); observed=[];targets={x['index']:x for x in flagged};starts={}
    for i,aid in enumerate(seq):
        if i in targets:
            x=targets[i];yes=all(k is None for k in x['held'])
            assert (f.policy_mask is not None)==yes
            if yes:assert not f.action_gaps and legal(f)==x['buttons']
            observed.append(dict(index=i,kind=x['task'],complete=yes,buttons=legal(f)))
            if yes and x['selected']==0 and x['task']=='SETUP' and 'SETUP' not in starts:starts['SETUP']=i
            if yes and x['task']=='RETAIN':starts['RETAIN']=i
        f=step(s,f,aid)
    assert f.done and not any(f.supported_actions)
    alternatives=[]
    if 'SETUP' in starts:
        ix=starts['SETUP'];n=targets[ix]['physical_hand']
        for origin in range(n):
            ee,ss,ff=open_at(seed,seq[:ix]);a=table(ff,n);assert a==Layout(tuple(range(n)),())
            before=ff.state.vector;ff=step(ss,ff,110+origin);b=a.advance(110+origin)
            assert table(ff,n)==b
            ff=step(ss,ff,179);b=b.advance(179);assert table(ff,n)==b and b.remaining[-1]==origin
            ff=step(ss,ff,110);b=b.advance(110);assert table(ff,n)==b
            ff=step(ss,ff,110);b=b.advance(179).advance(110);assert table(ff,n)==b
            wanted=b.selected[0];source=ee._source._current;card=source.choice_metadata['choices'][wanted]['card_identity']['observation_id']
            prior=ff.engine_steps;ff=step(ss,ff,172);assert ff.page!='SETUP_HAND' and ff.engine_steps==prior+1
            assert ff.state.vector[0:4]==before[0:4] and ff.state.vector[901]==before[901]
            alternatives.append(dict(input_index=ix,original_slot=origin,after_reselection=wanted,card=card,steps=1))
    if 'RETAIN' in starts:
        ix=starts['RETAIN'];e,s,f=open_at(seed,seq[:ix]);assert legal(f)==[172,179]
        orig=int(f.state.vector[1253]);f=step(s,f,179)
        assert legal(f)==[110,172] and f.state.vector[2684]==1
        f=step(s,f,110);assert f.state.vector[2684]==-1 and legal(f)==[172,179]
        f=step(s,f,172);assert e._raw.choice_metadata['selection']['task_name']!='RETAIN' or not e._raw.hand_order.active
        alternatives.append(dict(input_index=ix,sole_physical_card=orig,unselect_reselect_confirm=True))
    return dict(seed=seed,inputs=len(seq),natural_terminal=r['reason'],rows=observed,alternatives=alternatives)

def main():
    groups={r['seed']:r['found'] for r in json.loads((HERE/'SURVEY.json').read_text())}
    with ProcessPoolExecutor(2) as pool:out=list(pool.map(review,[(r,groups[r['seed']]) for _,r in rows(survey.RUNS/'discovery-300-v34') if r['seed'] in groups]))
    native=[dict(observation=i,actions=sorted(native_modal_ids(c.payload))) for i,c in enumerate(native_points()) if c.payload['screen']=='HAND_SELECT']
    assert len(native)==7
    obj=dict(base=survey.old.__name__,development_only=True,original_setup=native,old_seed_inputs=sum(r['inputs'] for r in out),rows=out,
             complete=sum(v['complete'] for r in out for v in r['rows']),tested_alternatives=sum(len(r['alternatives']) for r in out))
    write(HERE/'EMPTY.json',obj);print(obj['complete'],obj['tested_alternatives'],obj['old_seed_inputs'])
if __name__=='__main__':main()
