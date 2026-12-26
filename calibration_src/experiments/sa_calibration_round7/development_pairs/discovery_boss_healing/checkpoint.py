"""Replay the same checked decision four ways, using isolated, sequential copy-on-write processes."""
import json
import os
from tempfile import TemporaryDirectory
from .sources import HERE,cases,campaign,view
from . import edition
from ..following_combat.capture import replay,step,legal

def branch(e,s,f,a):
    before=view(e,f);options=e._raw.choice_metadata['choices']
    assert legal(f)==[110,111,112,177] and f.policy_mask==f.supported_actions and not f.action_gaps
    wire=None if a==177 else options[a-110]['card_identity']['observation_id']
    expected={c[1] for g in before['cards'] for c in g}
    after=view(e,step(s,f,a))
    added=[c for g in after['cards'] for c in g if c[1] not in expected]
    assert (not added) if wire is None else len(added)==1 and added[0][0]==wire and added[0][4]==min(0,added[0][3])
    assert after['actions'] and not after['gaps'] and after['queue']==0
    assert before['resources'][1:6]==after['resources'][1:6] and before['resources'][16:24]==after['resources'][16:24]
    return dict(action=a,expected=wire,added=added,before=before,after=after)

def run():
    output=[]
    for c in reversed(cases()):
        e,s,f=replay(edition,c['job'],c['prefix']);assert f.frame_id
        start_packet=e._raw.packet_sha256
        all_branches=[]
        with TemporaryDirectory() as temp:
            import traceback
            from pathlib import Path
            for a in (110,111,112,177):
                path=Path(temp)/f'{a}.json'
                pid=os.fork()
                if pid==0:
                    try:
                        result=branch(e,s,f,a)
                        path.write_text(json.dumps(result))
                        os._exit(0)
                    except BaseException:
                        path.write_text(traceback.format_exc())
                        os._exit(1)
                _,status=os.waitpid(pid,0)
                if status!=0:raise RuntimeError(path.read_text() if path.exists() else f'Child status {status}')
                result=json.loads(path.read_text())
                assert e._raw.packet_sha256==start_packet and legal(f)==[110,111,112,177]
                assert result['after']['hp']==result['before']['hp']+5*(c['index']==4939)
                print(c['index'],a,result['before']['hp'],result['after']['hp'],[(m[0],sum(m[10:])) for m in result['after']['visible']],flush=True)
                all_branches.append(result)
        row=dict(index=c['index'],seed=c['job']['seed'],prefix=len(c['prefix']),branches=all_branches)
        campaign.write(HERE/f"CHECKPOINT_{c['index']}.json",row);output.append(row)
    campaign.write(HERE/'CHECKPOINTS.json',dict(signature=edition.interface_signature().state_sha256,cases=output))
if __name__=='__main__':run()
