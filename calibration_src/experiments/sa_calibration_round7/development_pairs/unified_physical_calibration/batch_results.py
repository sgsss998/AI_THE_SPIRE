"""Audit the two executed development registrations independently of their coordinator progress counters."""
from collections import Counter
import gzip
import json
from . import campaign, cohorts, edition, fixed
from .registered_start import DEV_NAME
from ...late_shops.courier.training import fixed_evidence

def read_rows(path):
    with gzip.open(path,'rt') as source:
        return [json.loads(line) for line in source]

def development():
    folder=campaign.files.RUNS/DEV_NAME
    manifest=campaign.files.read(folder/'manifest.json')
    original=cohorts.read_source(manifest['replay_cohort'])
    assert manifest['environment']==campaign.environment(edition.__name__)
    assert manifest['jobs']==original['jobs'] and len(manifest['jobs'])==200
    raw=campaign.files.read(folder/'RESULT.json')
    assert raw['completed']==raw['requested']==200 and raw['manifest_sha256']==campaign.files.sha(folder/'manifest.json')
    rows=[]
    for part,digest in sorted(raw['shards'].items()):
        assert digest==campaign.files.sha(folder/part)
        rows.extend(read_rows(folder/part))
    assert len(rows)==200
    for job,row in zip(original['jobs'],rows,strict=True):
        assert job['seed']==row['seed'] and job['strategy']==row['strategy']
        assert row['determinism']['matched'] and row['determinism']['repeat_trace_sha256']==row['trace_sha256']
        assert campaign.receipt(row,job)==row['audited_process_sha256']
    issues=[dict(index=i,seed=r['seed'],floor=r['engine_floor'],reason=r['reason'],cause=r['cause'],
                 partial=r['incomplete_action_sets'],semantic=r['semantic_counts'],first_issue=r['first_issue'])
            for i,r in enumerate(rows) if r['reason'] not in campaign.files.TERMINAL or r['incomplete_action_sets'] or r['semantic_counts']]
    report=dict(signature=edition.interface_signature().state_sha256,registry=manifest['source_manifest_sha256'],
                results=raw,issues=issues,repeated=len(rows),registered_process_receipts=len(rows),
                source=str(folder.relative_to(campaign.files.HERE)),actions=sum(len(r['actions']) for r in rows))
    campaign.files.write(campaign.HERE/'DEVELOPMENT_200.json',report)
    return report

def fixed_results():
    sig=edition.interface_signature().metadata()
    directory=campaign.files.HERE/'regression'/sig['state_sha256']
    root=campaign.files.HERE.parents[1]
    checked=fixed.verify(root,edition.__name__,sig)
    extended=fixed_evidence.verify_continuations(root,sig,checked)
    assert checked['games']==checked['repeated_state_trajectories']==704
    rows=read_rows(directory/'games.jsonl.gz')
    more=campaign.files.read(directory/'CONTINUED_CAPS.json')['cases'] if checked['outcomes'].get('cap') else []
    by_index={r['index']:r for r in more}
    issues=[]
    outcomes=Counter()
    for i,row in enumerate(rows):
        onward=by_index.get(i,{})
        why=onward.get('outcome',row['reason']);outcomes[why]+=1
        miss=max(row['incomplete_action_sets'],onward.get('incomplete_action_sets',0))
        if why not in campaign.files.TERMINAL or miss:
            issues.append(dict(index=i,seed=row['seed'],outcome=why,partial=miss))
    assert set(by_index)=={i for i,r in enumerate(rows) if r['reason']=='cap'}
    report=dict(signature=sig['state_sha256'],source=str(directory.relative_to(campaign.files.HERE)),
                original=checked,continued=extended,outcomes=dict(outcomes),issues=issues,
                files={name:campaign.files.sha(directory/name) for name in ('process-manifest.json','games.jsonl.gz','RESULT.json','CONTINUED_CAPS.json') if (directory/name).is_file()})
    campaign.files.write(campaign.HERE/'FIXED_704.json',report)
    return report

if __name__=='__main__':
    import sys
    for name in sys.argv[1:] or ('development','fixed'):
        doc={'development':development,'fixed':fixed_results}[name]()
        print(name,len(doc['issues']),doc.get('outcomes',doc.get('results',{}).get('outcomes')),flush=True)
