"""Independently verify both registered batches and every originally capped prefix from the portable files."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path

def read(path):
    return json.loads(path.read_bytes())

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def rows(path):
    with gzip.open(path,'rt') as f:
        return [json.loads(line) for line in f]

def check(fixed,pilot):
    result=read(fixed/'RESULT.json')
    manifest=read(fixed/'process-manifest.json')
    capped=read(fixed/'CONTINUED_CAPS.json')
    menus=read(fixed/'PHYSICAL_PARTIAL_MENUS.json')
    data=rows(fixed/'games.jsonl.gz')
    assert result['archive_sha256']==capped['original_archive_sha256']==menus['archive']==sha(fixed/'games.jsonl.gz')
    assert result['registration_sha256']==capped['process_registration_sha256']==menus['registration']==sha(fixed/'process-manifest.json')
    assert len(data)==len(manifest['jobs'])==704
    assert len(set(x['seed'] for x in data))==704
    extensions={x['seed']:x for x in capped['cases']}
    incomplete={}
    for j,r in zip(manifest['jobs'],data,strict=True):
        seed=r['seed']
        assert seed==j['seed'] and r['repeat']['matched'] and r['repeat']['trace_sha256']==r['trace_sha256']
        assert r['process_rng']['process_initial_words']==j['initial_words']
        if r['reason']=='cap':
            x=extensions[seed]
            assert x['old_actions']==len(r['actions'])==300
            assert x['matched_original_prefix_frames']==301 and x['original_prefix_trace_sha256']==r['trace_sha256']
            assert x['new_actions']==300+len(x['remaining_actions']) and x['outcome']=='loss'
            assert x['repeat']['matched'] and x['final_frame_count']==x['new_actions']+1
            flags=x['incomplete_action_sets']
        else:
            assert r['reason']=='loss' and seed not in extensions
            flags=r['incomplete_action_sets']
        if flags:incomplete[seed]=flags
    assert len(extensions)==capped['naturally_completed']==11
    assert incomplete=={r['seed']:len(r['partial_menus']) for r in menus['cases']}
    trial=read(pilot/'RESULT.json')
    joblist=read(pilot/'manifest.json')['jobs']
    assert trial['manifest_sha256']==sha(pilot/'manifest.json') and len(joblist)==200
    played=[]
    for n,h in sorted(trial['shards'].items()):
        assert sha(pilot/n)==h
        played.extend(rows(pilot/n))
    assert len(played)==200 and len(set(r['seed'] for r in played))==200
    assert [r['seed'] for r in played]==[j['seed'] for j in joblist]
    for r,j in zip(played,joblist,strict=True):
        assert r['strategy']==j['strategy'] and r['reason']=='loss' and r['determinism']['matched']
        assert r['determinism']['repeat_trace_sha256']==r['trace_sha256'] and r['process_rng']['process_initial_words']==j['process_rng']['initial_words']
        assert not any(r[k] for k in ('incomplete_action_sets','first_partial','first_issue','first_semantic','exception','stop','semantic_counts','action_gap_counts'))
    summary=read(pilot/'TRIAGE.json')
    assert sum(len(r['actions']) for r in played)==summary['decisions']==trial['actions']==32670
    assert Counter(r['strategy'] for r in played)==trial['strategies']
    assert summary['counts']['natural_clean']==200 and summary['reached_by_act']==dict(act1=200,act2=4)
    return dict(fixed_completed=len(data),fixed_with_partial_menus=len(incomplete),partial_menus=sum(incomplete.values()),
        pilot_completed=len(played),pilot_steps=trial['actions'],pilot_max_floor=max(r['summary_floor'] for r in played))

if __name__=='__main__':
    import sys
    print(check(*map(Path,sys.argv[1:])))
