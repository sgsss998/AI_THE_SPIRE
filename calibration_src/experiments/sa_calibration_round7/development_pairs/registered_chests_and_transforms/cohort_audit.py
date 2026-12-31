"""Rebuild the counts from all original jobs and signed replay payloads, including regressions."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
from ..registered_unified_candidate import batch
from ..registered_joint_boundaries import campaign
from ..registered_room_and_timing import run as runner
from ..registered_target_receipts import leader,findings,seal
from . import edition

HERE=Path(__file__).resolve().parent
files=campaign.files


def load_route(path):
    with gzip.open(path,'rt') as stream:return json.load(stream)


def flags(row):
    result=[]
    if row['reason'] not in ('loss','win'):result.append('hard')
    if row['first_partial'] is not None:result.append('incomplete')
    if row['first_semantic'] is not None:result.append('semantic')
    if not row['determinism']['matched']:result.append('nondeterminism')
    return result


def first(row):
    candidates=[(row[k]['step'],k) for k in ('first_partial','first_semantic') if row[k]]
    if row['reason'] not in ('loss','win'):candidates.append((len(row['actions']),'stop'))
    return min(candidates,default=None)


def run():
    name=edition.__name__;sig=edition.interface_signature()
    sources=runner.runner_files(name)
    digest=hashlib.sha256(json.dumps(sources,sort_keys=True).encode()).hexdigest()
    root=HERE/'cohort'/sig.state_sha256/digest;report=root/'RESULT_0_of_1.json'
    result=files.read(report);assert result['signature']==sig.state_sha256 and result['runner']==digest and result['runner_sources']==sources
    tasks=batch.registered_tasks(sig.state_sha256,root)
    proof={p.name:files.sha(p) for p in (Path(seal.__file__),Path(leader.__file__),Path(findings.__file__),leader.ORIGINAL)}
    assert result['additional_target_validation']==proof
    enumerated={r['index']:r for r in result['rows']};assert len(enumerated)==result['count']==len(tasks)==367
    assert len({r['seed'] for r in enumerated.values()})==len(enumerated)
    old=HERE.parent/'registered_inventory_controls';ref=files.read(old/'AUDIT_367.json')
    oldroot=old/'cohort'/ref['signature']/ref['runner'];oldreport=oldroot/'RESULT_0_of_1.json'
    assert files.sha(oldreport)==ref['report_sha256']
    prior={r['index']:r for r in files.read(oldreport)['rows']};assert prior.keys()==enumerated.keys()
    original={}
    book=files.read(batch.census.HERE/'CENSUS_10000.json')
    for shard,sha in book['shards'].items():
        path=batch.census.FOLDER/shard
        assert files.sha(path)==sha
        start=int(path.name.split('-')[1].split('.')[0])*100
        with gzip.open(path,'rt') as rows:
            for idx,line in enumerate(rows,start):
                if idx in enumerated:original[idx]=json.loads(line)
    counts=Counter();changes=Counter();issues=Counter();prefix=Counter();moves=[]
    with edition.geometry.for_runtime(edition):
        shape=edition.geometry.describe(sig)
        for job,old_trace,actions,_,_ in tasks:
            idx=job['index'];entry=enumerated[idx];past=prior[idx];case=original[idx]
            file=root/'routes'/f'{idx:04}.json.gz';assert files.sha(file)==entry['record']
            pack=load_route(file);r=pack['row']
            assert pack['identity']==dict(job=job,original_trace=old_trace,manifest=batch.census.MANIFEST,signature=sig.state_sha256)
            assert case['trace_sha256']==old_trace and case['actions']==actions and flags(case)
            assert case['seed']==r['seed']==job['seed'] and r['strategy']==job['strategy']
            assert r['process_rng']['process_initial_words']==job['process_rng']['initial_words']
            assert r['determinism']['checked'] and r['determinism']['matched'] and r['determinism']['repeat_trace_sha256']==r['trace_sha256']
            assert r['audited_process_sha256']==entry['receipt']==campaign.receipt(r,job)
            assert leader.verify_row(r,shape,edition,job)==result['target_evidence'].get(str(idx),[])
            assert not r.get('legacy_finding_format') or r['semantic_counts'].get('legacy_semantic_finding',0)>0
            fact=flags(r);assert fact==entry['flags'] and entry['decisions']==len(r['actions'])
            assert entry['floor']==r['engine_floor'] and entry['end']==r['reason'] and entry['trace']==r['trace_sha256']
            boundary=first(r);assert (list(boundary) if boundary else None)==entry['first']
            newlabel='+'.join(fact) or 'clean';oldlabel='+'.join(past['flags']) or 'clean'
            counts[newlabel]+=1;changes[f'{oldlabel} -> {newlabel}']+=1
            common=next((j for j,(a,b) in enumerate(zip(actions,r['actions'])) if a!=b),min(len(actions),len(r['actions'])))
            assert common==entry['old_prefix']
            old_first=first(case)[0]
            if not fact:prefix['same_old_action_prefix' if common>=old_first else 'changed_before_original_problem']+=1
            if newlabel!=oldlabel:
                moves.append(dict(index=idx,before=oldlabel,after=newlabel,old_first=old_first,original_prefix=common))
            if fact:
                earliest=boundary[0];labels=[]
                if r['first_partial'] and r['first_partial']['step']==earliest:labels.append('menu: '+', '.join(r['first_partial']['after']['gaps']))
                if r['first_semantic'] and r['first_semantic']['step']==earliest:labels.append('semantic: '+', '.join(x.get('message',x['kind']) for x in r['first_semantic']['findings']))
                if 'hard' in fact and len(r['actions'])==earliest:labels.append('end: '+', '.join(r['cause']))
                issues[' | '.join(labels)]+=1
    assert dict(counts)==result['counts']
    out=dict(signature=sig.state_sha256,runner=digest,report_sha256=files.sha(report),source_manifest=batch.census.MANIFEST,
        unique_jobs=len(original),counts=dict(counts),clean_prefix_comparison=dict(prefix),previous=files.sha(oldreport),
        compared_to=ref['signature'],migrations=dict(changes),changed_games=moves,first_issues=dict(issues.most_common()))
    files.write(HERE/'AUDIT_367.json',out)
    print(dict(counts),dict(changes),dict(prefix),flush=True)

if __name__=='__main__':run()
