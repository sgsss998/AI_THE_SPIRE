"""Replay the same development strategy to retain its next independent stop, or its natural end."""
import json
from . import original,edition
from ..joint_reward_stops import source
from ..combined_hand_and_sear.campaign import run_job
from ..gremlin_thieves.probe import snapshot

def run():
    case=source.campaign.read(original.CASE)
    expected=source.campaign.read(original.HERE/'CHECK.json')
    signature=edition.interface_signature().state_sha256
    assert expected['signature']==signature
    job=case['job'];_,data=run_job(job,edition.__name__,2000);row=json.loads(data)
    assert expected['natural']['trace']==row['trace_sha256'] and row['determinism']['matched']
    a=row['actions'];e,s,f=source.replay(edition,job,a[:-3]);frames=[]
    for k in [*a[-3:],None]:
        frames.append(dict(page=f.page,engine_steps=f.engine_steps,action=k,legal=source.legal(f),frame=snapshot(e,f)))
        if k is not None:f=source.step(s,f,k)
    source.campaign.write(original.HERE/'SUCCESSOR.json',dict(job=job,signature=signature,trace=row['trace_sha256'],actions=a,
        engine_floor=row['engine_floor'],frames=frames))
    print(len(a),row['engine_floor'],frames[-1]['page'],signature,flush=True)
if __name__=='__main__':run()
