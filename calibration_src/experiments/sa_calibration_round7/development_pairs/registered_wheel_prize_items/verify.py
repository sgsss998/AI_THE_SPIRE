"""Execute both original buttons, then replay the complete registered policy twice."""
import gzip
import json
from ..registered_dagger_roster.integration import geometry_for
from ..registered_family_candidate import edition as base,geometry
from ..registered_joint_boundaries.campaign import receipt
from ..calibrated_worker import build
from ..following_combat.capture import replay,step,legal
from ..registered_wheel_removal.source import current
from .original import HERE,CASES,OLD,campaign
from . import candidate,session
from experiments.ordinary_reward_hooks193.audit import RETAIL

def check(i):
    case=campaign.files.read(CASES/'cases'/f'{i:04}.json')
    path=next((OLD/'cohort'/case['sig']).glob(f'*/routes/{i:04}.json.gz'))
    assert campaign.files.sha(path)==case['route']
    with gzip.open(path,'rt') as source:prior=json.load(source)['row']
    prefix=prior['actions'][:case['step']]
    records=[]
    for branch,aid in [('claim',110),('leave',171)]:
        filename=HERE/f'RETAIL_{i}_{branch}.json'
        original=campaign.files.read(filename)
        assert original['source']==RETAIL and original['registered']==case['route']
        e,s,f=replay(candidate,case['job'],prefix)
        assert e._raw.packet_sha256==case['raw']
        rows=[]
        for j,r in enumerate(original['rows']):
            if j:
                before=f;f=step(s,f,aid)
                assert not candidate.checks.audit_transition(before,aid,f)
            assert not candidate.checks.audit_frame(f)
            x=current(e,f); v=f.state.vector
            assert list(v[:2])==r['hp'] and v[2]==r['gold'] and v[3]==r['floor']
            assert [c[:2] for c in x['master']]==r['deck'] and x['held']==r['relics'] and list(x['keys'])==r['keys']
            assert x['belt']==[p[0] if p[0]!='Potion Slot' else None for p in r['belt']]
            if r['screen']=='COMBAT_REWARD':
                native={110+k for k in range(len(r['rows']))}|({171} if 'proceed' in r['commands'] else set())
                assert set(legal(f))==native and not f.action_gaps and f.policy_mask==f.supported_actions
                if not j:assert r['rows'][0]['relic']['id']==original['generated_item']
            else:assert r['screen']=='MAP' and v[6]==5
            rows.append(dict(hp=r['hp'],gold=r['gold'],slots=len(x['belt']),held=x['held'],menu=legal(f),page=f.page))
        records.append(dict(original=campaign.files.sha(filename),branch=branch,rows=rows))
    w=build(geometry_for(candidate.runtime,geometry))
    k,encoded=w(case['job'],candidate.__name__,2000)
    data=json.loads(encoded)
    assert k==i and data['determinism']['matched'] and data['audited_process_sha256']==receipt(data,case['job'])
    assert data['actions'][:len(prefix)]==prefix
    target=HERE/f'ROUTE_{i}.json.gz';target.write_bytes(gzip.compress(encoded.encode(),mtime=0))
    report=dict(index=i,signature=candidate.interface_signature().state_sha256,old_step=len(prefix),
                original_branches=records,origin=case['route'],trace=campaign.files.sha(target),
                decisions=len(data['actions']),reason=data['reason'],floor=data['engine_floor'],
                first_semantic=data['first_semantic'],first_partial=data['first_partial'],cause=data['cause'])
    campaign.files.write(HERE/f'PAIRED_{i}.json',report)
    print(i,len(prefix),report['decisions'],report['floor'],report['reason'],flush=True)

if __name__=='__main__':
    import sys
    for i in map(int,sys.argv[1:]):check(i)
