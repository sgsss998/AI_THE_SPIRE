"""Verify the cumulative picker release in a single replay of all 466 historical hands."""
import json
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from . import candidate,session,audit
from ..card_potions.verify import old
from ...campaign import write
from ...triage import rows
from ...wall.verify import step,legal

def replay(job):
    row,views=job;e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(row['seed']);cases=[]
    for i,a in enumerate(row['actions']):
        if i in views:
            original=views[i];drops,uses,full=session.menu(f,e._raw)
            have=set(legal(f));assert drops|uses<=have
            assert f.policy_mask is not None or f.action_gaps
            assert drops=={105+j for j,v in enumerate(original['belt']) if v}
            assert not audit.audit_frame(f)
            cases.append(dict(index=i,belt=original['belt'],usable=sorted(uses),discard=sorted(drops),
                  complete=f.policy_mask is not None,gaps=f.action_gaps))
        after=step(s,f,a);assert not audit.audit_transition(f,a,after);f=after
    return dict(seed=row['seed'],steps=len(row['actions']),ending=f.page,cases=cases)

def run():
    root=session.HERE.parent;k=json.loads((root/'BELT.json').read_text())
    loc={r['seed']:{c['index']:c for c in r['cases']} for r in k['rows']};records=[(r,loc[r['seed']]) for _,r in rows(old.survey.RUNS/'discovery-300-v34') if r['seed'] in loc]
    with ProcessPoolExecutor(3) as pool: games=list(pool.map(replay,records))
    cases=[c for r in games for c in r['cases']];remaining=[c for c in cases if not c['complete']]
    assert len(cases)==466 and len(remaining)==8 and all('SMOKE_BOMB' in c['belt'] for c in remaining)
    write(session.HERE/'ALL_466.json',dict(games=len(games),old_inputs=sum(g['steps'] for g in games),cases=len(cases),complete=len(cases)-len(remaining),
        still_partial=len(remaining),old_policy_endings=dict(Counter(g['ending'] for g in games)),records=games))
    print(len(games),sum(g['steps'] for g in games),len(cases),len(remaining))
if __name__=='__main__':run()
