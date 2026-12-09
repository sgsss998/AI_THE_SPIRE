from concurrent.futures import ProcessPoolExecutor
import json
from . import runtime,kernel
from ..card_potions.verify import old
from ...triage import rows
from ...campaign import write
from ...wall.verify import legal,step
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError

def check(job):
    r,i=job;e=runtime.make_engine();s=runtime.make_session(e);f=s.reset(r['seed'])
    for a in r['actions'][:i]:f=step(s,f,a)
    slot=next(j for j,w in enumerate(f.state.vector[17:22]) if w==38)
    f=step(s,f,70+slot);assert f.state.vector[-1]==151
    first=f
    # Name the wait explicitly when the last legal original animation update is reached.
    aid=172 if 172 in legal(f) else 110
    for ticks in (151,152):
        try:s.step(aid,frame_id=f.frame_id,action_version=f.action_version,elapsed_ticks=ticks)
        except UnverifiedSemanticsError:pass
        else:raise AssertionError('Expired input was accepted')
    f=s.step(aid,frame_id=f.frame_id,action_version=f.action_version,elapsed_ticks=150);assert f.state.vector[-1]==1
    try:step(s,first,223)
    except StaleFrameError:pass
    else:raise AssertionError('Expired frame was accepted')
    assert not runtime.checks.audit_frame(f)
    before=f;f=step(s,f,223);issues=runtime.checks.audit_transition(before,223,f)
    assert not issues,(i,issues)
    assert f.page=='COMBAT_REWARD' and legal(f)==[171] and f.state.vector[-1]==0
    result=dict(seed=r['seed'],index=i,target_control=aid,frames_after_input=1,hp_before=before.state.vector[0],reward_hp=f.state.vector[0],
                actual_rewards=f.state.vector[322:328],ending_actions=legal(f))
    leave=step(s,f,171);result['after_proceed']=leave.page;return result
def main():
    data=json.loads((kernel.HERE.parent/'residual_potions/ALL_466.json').read_text())
    go={g['seed']:[c['index'] for c in g['cases'] if not c['complete']] for g in data['records']}
    jobs=[(r,i) for _,r in rows(old.survey.RUNS/'discovery-300-v34') for i in go.get(r['seed'],[])]
    with ProcessPoolExecutor(2) as pool:r=list(pool.map(check,jobs))
    assert len(r)==8;write(kernel.HERE/'SMOKE_8.json',dict(cases=r));print(len(r))
if __name__=='__main__':main()
