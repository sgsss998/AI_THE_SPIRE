"""Recheck distinct problem games from complete immutable source shards using the original seeds and policies."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
import gzip,json
from collections import Counter
from pathlib import Path
from ..development_census import census
from . import campaign,edition

def replay(task):
    job,old,registry,sig=task
    path=campaign.HERE/'exception_routes'/sig/f'{job["index"]:04}.json.gz'
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        data=json.loads(gzip.decompress(path.read_bytes()))
        if data['registry']!=registry or data['signature']!=sig or data['job']!=job or data['source_trace']!=old['trace']:raise ValueError('Checkpoint no longer matches registration')
        run=data['row']
    else:
        idx,encoded=campaign.worker(job,campaign.DEFAULT,2000);run=json.loads(encoded)
        assert idx==job['index'] and run['seed']==job['seed'] and run['determinism']['matched']
        assert run['audited_process_sha256']==campaign.receipt(run,job)
        data=dict(registry=registry,signature=sig,job=job,source_trace=old['trace'],row=run)
        tmp=path.with_suffix('.partial')
        tmp.write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),mtime=0))
        tmp.replace(path)
    assert run['determinism']['matched'] and run['audited_process_sha256']==campaign.receipt(run,job)
    flags=classify(run)
    return dict(index=job['index'],seed=job['seed'],old=old['flags'],source_trace=old['trace'],now=flags,ending=run['reason'],floor=run['engine_floor'],
        decisions=len(run['actions']),gaps=run['incomplete_action_sets'],semantic=run['semantic_counts'],page=run['page'],cause=run['cause'],
        first_issue=next((dict(step=x['step'],before=x['before']['page'],after=x['after']['page']) for x in [run['first_issue']] if x and isinstance(x.get('before'),dict) and isinstance(x.get('after'),dict)),None),
        record=campaign.files.sha(path))

def classify(row):
    flags=[]
    if row['reason'] not in ('win','loss'):flags.append('hard')
    if row['first_partial'] is not None:flags.append('incomplete')
    if row['first_semantic'] is not None:flags.append('semantic')
    if not row['determinism']['matched']:flags.append('nondeterminism')
    return flags

def run(scope,limit,workers):
    book=census.HERE/f'CENSUS_{scope}.json';reg=campaign.files.read(book)
    assert reg['source_manifest']==census.MANIFEST and reg['scope']==scope
    archive=census.FOLDER;all_jobs=campaign.files.read(archive/'manifest.json')['jobs']
    semantic=[i for g in reg['first_semantic'] for i in g['indices']]
    group_heads=[g['example']['index'] for g in reg['hard_stops']+reg['first_incomplete']]
    order=list(dict.fromkeys(semantic+group_heads+reg['indices']))
    assert set(order)==set(reg['indices'])
    if not 0<limit<=len(order):raise ValueError('Invalid size')
    selected=order[:limit];need=set(selected);old={}
    for ix in sorted({i//100 for i in need}):
        fn=f'shard-{ix:04d}.jsonl.gz';assert campaign.files.sha(archive/fn)==reg['shards'][fn]
        with gzip.open(archive/fn,'rt') as stream:
            for pos,line in enumerate(stream):
                idx=ix*100+pos
                if idx in need:
                    orig=json.loads(line);assert orig['seed']==all_jobs[idx]['seed']
                    old[idx]=dict(flags=classify(orig),trace=orig['trace_sha256'])
    sig=edition.interface_signature().state_sha256
    lock=campaign.files.sha(book)
    tasks=[(all_jobs[i],old[i],census.MANIFEST,sig) for i in selected]
    with ProcessPoolExecutor(workers) as pool:rows=list(pool.map(replay,tasks,chunksize=1))
    tally=Counter('+'.join(r['now']) or 'clean_natural' for r in rows)
    out=dict(signature=sig,source=lock,count=limit,registered_scope=scope,order='first semantic witnesses, then representatives, then remaining indices',
             counts=dict(tally),rows=rows)
    campaign.files.write(campaign.HERE/f'EXCEPTIONS_{scope}_{limit}.json',out)
    print(tally,flush=True)

if __name__=='__main__':
    parser=ArgumentParser();parser.add_argument('scope',type=int);parser.add_argument('limit',type=int);parser.add_argument('--workers',default=2,type=int)
    a=parser.parse_args();run(a.scope,a.limit,a.workers)
