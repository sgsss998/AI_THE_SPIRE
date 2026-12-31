"""Replay the 72 development trajectories with potion gaps and test both sides of the real seed 15 fork."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import json
from pathlib import Path
from . import belt, belt_candidate as candidate, survey
from ..campaign import write
from ..triage import rows
from ..wall.verify import legal,step
HERE=Path(__file__).resolve().parent


def load(seed,acts):
    e=candidate.make_engine();ss=candidate.make_session(e);f=ss.reset(seed)
    for a in acts:f=step(ss,f,a)
    return e,ss,f

def groups():
    table=json.loads((HERE/'ALL_HANDS.json').read_text());out={}
    for row in table['with_hand']:
        obs={r['index']:r for r in row['observations'] if r['missing_drop']}
        if obs:out[row['seed']]=obs
    assert len(out)==72 and sum(len(o) for o in out.values())==466
    return out


def trajectory(pair):
    row,wanted=pair;e,ss,f=load(row['seed'],[]);cases=[];branches={}
    for i,a in enumerate(row['actions']):
        if i in wanted:
            prev=wanted[i];spec=belt.menu(f,e._raw)
            if spec is None:raise AssertionError((row['seed'],i,f.page,legal(f),f.action_gaps,prev))
            expected_drop,expected_use,all_belt=spec
            now=set(legal(f));missing=sorted((expected_drop|expected_use)-now)
            cases.append(dict(index=i,page=f.page,old_full=prev['full'],old_missing=prev['missing_drop'],
                              new_full=f.policy_mask is not None,gaps=f.action_gaps,belt=prev['belt'],
                              verified_drops=sorted(expected_drop&now),verified_drinks=sorted(expected_use&now),missing=missing))
            if expected_drop<=now:
                potion=next(k for k in prev['belt'] if k)
                branches.setdefault((potion,f.page,int(prev['selected']>0)),(i,sorted(expected_drop)[0]))
        f=step(ss,f,a)
    if row['reason']=='loss':assert f.done and e._source._env.lost and not legal(f),(row['seed'],f.page,legal(f))
    assert int(f.state.vector[3])==row['engine_floor'],(row['seed'],f.state.vector[3],row['engine_floor'])
    # Use at least one alternative physical discard per type/phase in this trajectory.
    details=[]
    for (potion,page,selected),(i,aid) in branches.items():
        ee,sf,old=load(row['seed'],row['actions'][:i]);after=step(sf,old,aid);v=old.state.vector;w=after.state.vector
        expected=list(v[17:22]);expected[aid-105]=0
        assert list(w[17:22])==expected and w[0:17]==v[:17] and w[1253:1313]==v[1253:1313]
        assert w[2684:2694]==v[2684:2694] and w[-belt.WIDTH:]==v[-belt.WIDTH:]
        details.append(dict(index=i,potion=potion,page=page,selected=selected,physical_slot=aid-105))
    return dict(seed=row['seed'],old_inputs=len(row['actions']),terminal=row['reason'],cases=cases,alternative_discards=details)


def seed15():
    records=[json.loads(l) for l in (HERE.parents[2]/'native_runtime/compact_fixture_hand_potion193_seed15/hand_audit/commands.jsonl').read_text().splitlines()]
    acts=[r['aid'] for r in records[:60]];true=json.loads((HERE/'NATIVE_EXPLOSIVE.json').read_text())['potion']
    forks={}
    for aid in (70,105):
        e,ss,f=load(15,acts);prior=list(f.state.vector);assert legal(f)==[70,105,110,172,179]
        pending=step(ss,f,aid);v=pending.state.vector
        assert legal(pending)==[110,172,179] and v[17]==0 and v[994]==18 and v[28]==1 and v[0]==34
        final=step(ss,pending,172);w=final.state.vector;assert w[-belt.WIDTH:]==belt.ZERO
        forks[aid]=dict(pending=v,result=w,actions=legal(pending))
        assert (w[994],w[0],w[17])==(8 if aid==70 else 18,34,0)
    a,b=forks[70],forks[105];assert a['pending'][:-belt.WIDTH]==b['pending'][:-belt.WIDTH] and a['pending'][-belt.WIDTH:]!=b['pending'][-belt.WIDTH:]
    assert a['actions']==b['actions'] and [r['state']['monsters'][0][1] for r in true]==[18,18,8]
    from hashlib import sha256
    h=lambda v:sha256(json.dumps(v).encode()).hexdigest()
    return dict(seed=15,input_prefix=acts,hp=[18,18,8],previous_width=len(a['pending'])-belt.WIDTH,
             collision_hash=h(a['pending'][:-belt.WIDTH]),old_state_differences=0,legal_when_belt_empty=a['actions'],
             drink_tail=a['pending'][-belt.WIDTH:],discard_tail=b['pending'][-belt.WIDTH:],post_confirm_enemy_health=[a['result'][994],b['result'][994]],
             selected_same_in_original=true[0]['physical_selected']==true[1]['physical_selected'],
             selected_uuid_discarded_in_original=true[0]['physical_selected'][0][0] in true[2]['discard_uuids'])


def main():
    cases=groups();jobs=[(r,cases[r['seed']]) for _,r in rows(survey.RUNS/'discovery-300-v34') if r['seed'] in cases]
    with ProcessPoolExecutor(3) as workers:out=list(workers.map(trajectory,jobs))
    pairs=[c for r in out for c in r['cases']]
    obj=dict(development_only=True,baseline=survey.old.__name__,base=candidate.parent.__name__,old_games=300,affected=len(jobs),old_observations=9268,
             affected_cases=len(pairs),false_complete_before=sum(p['old_full'] for p in pairs),
             complete_after=sum(p['new_full'] for p in pairs),still_missing_proven_controls=[p for p in pairs if p['missing']],
             alternative_branches=sum(len(r['alternative_discards']) for r in out),original_inputs_replayed=sum(r['old_inputs'] for r in out),
             collision=seed15(),rows=out);write(HERE/'BELT.json',obj)
    print({k:v for k,v in obj.items() if k not in ('rows','collision','still_missing_proven_controls')},len(obj['still_missing_proven_controls']))
if __name__=='__main__':main()
