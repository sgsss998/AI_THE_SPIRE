"""Independently reconstruct cohort verdicts from the original 100 shards and every replay."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
from ..registered_chests_and_transforms import cohort_audit as records
from . import edition, run as campaign


def audit(runtime, directory, prior_directory, runner_sources, verify_extended):
    signature = runtime.interface_signature()
    digest = sha256(json.dumps(runner_sources,sort_keys=True).encode()).hexdigest()
    root = directory/'cohort'/signature.state_sha256/digest
    report = root/'RESULT_0_of_1.json'
    results = records.files.read(report)
    assert (results['entry'],results['shard'],results['shards']) == (runtime.__name__,0,1)
    assert results['signature']==signature.state_sha256 and results['runner']==digest
    assert results['runner_sources']==runner_sources and results['source_manifest']==records.batch.census.MANIFEST
    jobs=records.batch.registered_tasks(signature.state_sha256,root)
    rows={r['index']:r for r in results['rows']}
    indices={job['index'] for job,*rest in jobs}
    assert indices==set(rows) and len(rows)==len(results['rows'])==len(jobs)==results['count']==367
    assert len({r['seed'] for r in rows.values()})==367
    assert {p.name for p in (root/'routes').glob('*.json.gz')}=={f'{i:04}.json.gz' for i in indices}
    book=records.files.read(records.batch.census.HERE/'CENSUS_10000.json')
    originals={}
    for shard,checksum in book['shards'].items():
        path=records.batch.census.FOLDER/shard
        assert records.files.sha(path)==checksum
        start=int(shard.split('-')[1].split('.')[0])*100
        with records.gzip.open(path,'rt') as handle:
            for i,line in enumerate(handle,start):
                if i in indices:
                    originals[i]=json.loads(line)
    assert set(originals)==indices and len(book['shards'])==100
    previous=records.files.read(prior_directory/'AUDIT_367.json')
    previous_file=prior_directory/'cohort'/previous['signature']/previous['runner']/'RESULT_0_of_1.json'
    assert records.files.sha(previous_file)==previous['report_sha256']
    old={r['index']:r for r in records.files.read(previous_file)['rows']}
    assert set(old)==indices
    counts, migrations, causes, prefixes = Counter(), Counter(), Counter(), Counter()
    changes=[]
    extra={}
    with runtime.geometry.for_runtime(runtime):
        shape=runtime.geometry.describe(signature)
        for job,old_trace,actions,_,_ in jobs:
            i=job['index']
            item,original=rows[i],originals[i]
            file=root/'routes'/f'{i:04}.json.gz'
            assert records.files.sha(file)==item['record']
            route=records.load_route(file)
            assert route['identity']==dict(job=job,original_trace=old_trace,manifest=results['source_manifest'],signature=signature.state_sha256)
            row=route['row']
            assert original['trace_sha256']==old_trace and original['actions']==actions and records.flags(original)
            assert row['strategy']==job['strategy'] and original['seed']==job['seed']==row['seed']==item['seed']
            assert row['process_rng']['process_initial_words']==job['process_rng']['initial_words']
            assert row['determinism']['checked'] and row['determinism']['matched']
            assert row['determinism']['repeat_trace_sha256']==row['trace_sha256']==item['trace']
            assert row['audited_process_sha256']==item['receipt']==records.campaign.receipt(row,job)
            proof=verify_extended(row,shape,runtime,job)
            if proof:
                extra[str(i)]=proof
            flags=records.flags(row)
            assert flags==item['flags'] and item['end']==row['reason'] and item['floor']==row['engine_floor']
            assert len(row['actions'])==item['decisions']
            first=records.first(row)
            assert item['first']==(list(first) if first else None)
            before='+'.join(old[i]['flags']) or 'clean'
            after='+'.join(flags) or 'clean'
            counts[after]+=1
            migrations[f'{before} -> {after}']+=1
            matching=next((j for j,(a,b) in enumerate(zip(actions,row['actions'])) if a!=b),min(len(actions),len(row['actions'])))
            assert matching==item['old_prefix']
            old_first=records.first(original)[0]
            if not flags:
                prefixes['same_old_action_prefix' if matching>=old_first else 'changed_before_original_problem']+=1
            if before!=after:
                changes.append(dict(index=i,before=before,after=after,old_first=old_first,original_prefix=matching))
            if first:
                step=first[0]
                labels=[]
                for key in ('first_partial','first_semantic'):
                    fault=row[key]
                    if fault and fault['step']==step:
                        if key=='first_partial':
                            labels.append('menu: '+', '.join(fault['after']['gaps']))
                        else:
                            labels.append('semantic: '+', '.join(x.get('message',x['kind']) for x in fault['findings']))
                if 'hard' in flags and step==item['decisions']:
                    labels.append('end: '+', '.join(row['cause']))
                causes[' | '.join(labels)]+=1
    assert dict(counts)==results['counts'] and extra==results['target_evidence']
    out=dict(signature=signature.state_sha256,runner=digest,report_sha256=records.files.sha(report),
             source_manifest=results['source_manifest'],unique_jobs=len(indices),counts=dict(counts),
             clean_prefix_comparison=dict(prefixes),previous=records.files.sha(previous_file),
             compared_to=previous['signature'],migrations=dict(migrations),changed_games=changes,
             first_issues=dict(causes.most_common()))
    records.files.write(directory/'AUDIT_367.json',out)
    print(dict(counts),dict(migrations),dict(prefixes),flush=True)
    return out


if __name__=='__main__':
    audit(edition,campaign.HERE,records.HERE,campaign.sources(),campaign.verify)
