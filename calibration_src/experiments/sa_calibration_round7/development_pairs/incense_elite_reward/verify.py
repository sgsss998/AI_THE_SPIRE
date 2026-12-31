"""Check actual original pickup order and identity, then repeat the development seed."""
from ...background_native.offscreen_probe import RETAIL
from ..bowl_doll_followups import paired
from ..discovery_after_casualty import natural
from ..following_combat.capture import legal,replay,step
from ..joint_reward_stops.source import campaign
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import edition,original

def run():
    case=campaign.read(original.CASE);job=case['job'];summary=[]
    for label,actions in original.PLANS.items():
        p=original.HERE/f'RETAIL_{label}.json'
        native=campaign.read(p)
        assert native['physical_start']==case['packet'] and native['source']==RETAIL and native['plan']==actions
        e,s,f=replay(edition,job,case['actions']);trace=[]
        errors={x['at']:x['error'] for x in native['errors']}
        assert set(errors)=={j for j,cmd in enumerate(actions) if cmd.startswith('try')}
        for j,row in enumerate(native['rows']):
            actual=paired.retail(row);model=paired.model(e,f)
            paired.compare(model,actual)
            if j:
                prev=native['rows'][j-1];d=prev['deck']
                assert row['deck'][:len(d)]==d
                if actions[j-1].startswith('take'):
                    assert row['deck'][len(d):]==[prev['cards'][int(prev['cmd'].split()[1])]]
                else:assert row['deck']==d
            a=None
            if j<len(actions):
                cmd=row['cmd'].split()
                if cmd[0]=='choose':a=model['controls'][int(cmd[1])]
                elif cmd==['proceed']:a=171
                elif cmd==['skip']:a=177
                elif cmd[:2]==['potion','discard']:a=105+int(cmd[2])
                elif cmd[:2]==['potion','use']:
                    assert 70+int(cmd[2]) not in legal(f) and 'cannot be used' in errors[j]
                else:raise ValueError(cmd)
                if a is not None:
                    old=f;f=step(s,f,a)
                    assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(old,a,f)
            trace.append(dict(original=row.get('cmd'),action=a,state=actual))
        summary.append(dict(branch=label,native=campaign.sha(p),frames=trace))
    result=bind(natural.one,edition=edition)(dict(job=job,prefix=case['actions']))
    assert result['unchanged_prefix'] and result['decisions']>len(case['actions'])
    out=dict(signature=edition.interface_signature().state_sha256,retail=RETAIL,case=campaign.sha(original.CASE),
        checked_frames=sum(len(x['frames']) for x in summary),branches=summary,natural=result)
    campaign.write(original.HERE/'CHECK.json',out)
    print(out['checked_frames'],result,flush=True)
if __name__=='__main__':run()
