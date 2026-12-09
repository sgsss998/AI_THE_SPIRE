"""Retain the fixed historic selector and independently repeat every job from its recorded process words."""
import argparse,gzip,hashlib,json,os,secrets,time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor,as_completed
from importlib import import_module
from pathlib import Path
from types import ModuleType,SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .... import regression as original,episode
from ....seven_runner import regression as old
from . import campaign,geometry
HERE=Path(__file__).parent
def sha(data):return hashlib.sha256(data).hexdigest()
def atom(path,data):
    tmp=path.with_suffix('.partial');tmp.write_bytes(data);os.replace(tmp,path)
def encoded(obj):return (json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n').encode()
def once(module,sig,old_row,job):
    target=ModuleType('fixed_sample');target.interface_signature=module.interface_signature
    target.make_engine=lambda:module.make_engine(process_words=job['initial_words'],purchase_sound=job['shop_pitch'])
    target.make_session=module.make_session;history=hashlib.sha256()
    result={}
    class Watch(old.EndpointView):
        def __init__(self,*args):super().__init__(*args);result['session']=self.session
        def observe(self,f):
            history.update(episode.fingerprint(f));return super().observe(f)
    replay=bind(old.play,EndpointView=Watch,importlib=SimpleNamespace(import_module=lambda name:target))
    with geometry.using(sig):row=replay((module.__name__,sig.observation_dimension,old_row))
    ledger=result['session'].process_record()
    if ledger['process_initial_words']!=job['initial_words'] or ledger['audible_purchase']!=job['shop_pitch']:raise ValueError('Wrong process initial state')
    row.update(process_rng=ledger,trace_sha256=history.hexdigest());return row
def play(task):
    edition,old_row,job=task;module=import_module(edition);sig=module.interface_signature()
    a=once(module,sig,old_row,job);b=once(module,sig,old_row,job)
    if a!=b:raise ValueError('Repeated public decisions, physical process inputs, or outputs differ')
    a['repeat']=dict(matched=True,process_initial_words=job['initial_words'],trace_sha256=b['trace_sha256'])
    return job['index'],a

def main(edition,workers):
    module=import_module(edition);sig=module.interface_signature().metadata()
    original_file=original.PARENT/'regression/RESULT.json';reference=original.read(original.PARENT/'RELEASE.json')['files']['regression/RESULT.json']
    if original.sha(original_file)!=reference:raise ValueError('Historic fixed reference changed')
    records=original.read(original_file)['records']
    if len(records)!=704 or len({r['seed'] for r in records})!=704 or not all(r['action_sha256']==original.digest(r['actions']) for r in records):
        raise ValueError('Invalid fixed 704')
    folder=original.HERE/'regression'/sig['state_sha256'];folder.mkdir(parents=True,exist_ok=True)
    checkpoint=folder/'process-checkpoints';checkpoint.mkdir(exist_ok=True)
    manifest=folder/'process-manifest.json'
    setup=dict(edition=edition,reference_sha256=reference,interface=sig,runner_sha256=original.sha(Path(__file__)))
    if manifest.exists():
        registered=json.loads(manifest.read_bytes())
        for key,v in setup.items():
            if registered[key]!=v:raise ValueError('Cannot resume a different registration')
    else:
        master=secrets.token_hex(32)
        jobs=[dict(index=i,seed=r['seed'],initial_words=campaign.words(master,i),shop_pitch=True) for i,r in enumerate(records)]
        registered=dict(**setup,process_master=master,jobs=jobs,historical_process_inputs='unknown; process words are independently assigned for this candidate')
        atom(manifest,encoded(registered))
    jobs=registered['jobs'];manifest_hash=original.sha(manifest);start=time.monotonic()
    def stored(i):
        p=checkpoint/f'{i:04d}.json.gz'
        if not p.exists():return None
        wrapped=json.loads(gzip.decompress(p.read_bytes()))
        if wrapped['registration']!=manifest_hash or wrapped['index']!=i or wrapped['row']['seed']!=records[i]['seed'] or wrapped['row']['process_rng']['process_initial_words']!=jobs[i]['initial_words']:
            raise ValueError('Mismatched saved fixed result')
        return wrapped['row']
    missing=[i for i in range(len(jobs)) if stored(i) is None]
    with ProcessPoolExecutor(workers) as pool:
        work={pool.submit(play,(edition,records[i],jobs[i])):i for i in missing}
        for future in as_completed(work):
            i,r=future.result();assert i==work[future]
            atom(checkpoint/f'{i:04d}.json.gz',gzip.compress(encoded(dict(index=i,registration=manifest_hash,row=r)),compresslevel=3,mtime=0))
    rows=[stored(i) for i in range(len(records))]
    archive=folder/'games.jsonl.gz';atom(archive,gzip.compress(b''.join(encoded(r) for r in rows),compresslevel=5,mtime=0))
    changed=[r for r in rows if r['first_different_decision'] or (r['reason'],r['page'],r['engine_floor'])!=(r['previous'],r['previous_page'],r['previous_floor'])]
    result=dict(interface=sig,edition=edition,reference_sha256=reference,archive_sha256=original.sha(archive),summary=original.summarize(rows),
        changed=[{k:v for k,v in r.items() if k!='actions'} for r in changed],
        lost_natural_end=[r['seed'] for r in rows if r['previous'] in original.NATURAL and r['reason'] not in original.NATURAL],
        newly_natural_end=[r['seed'] for r in rows if r['reason'] in original.NATURAL and r['previous'] not in original.NATURAL],
        transitions=dict(Counter(f"{r['previous_page']} -> {r['page']}" for r in changed)),elapsed_seconds=round(time.monotonic()-start,2),
        registration_sha256=manifest_hash,n_independent_process_initial_states=len({tuple(j['initial_words']) for j in jobs}),identical_full_state_repeats=sum(r['repeat']['matched'] for r in rows))
    atom(folder/'RESULT.json',encoded(result));print(str(folder),result['summary'],result['identical_full_state_repeats'],flush=True)
if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('--edition',default=campaign.DEFAULT_EDITION);cli.add_argument('--workers',type=int,default=3,choices=range(1,17));args=cli.parse_args();main(args.edition,args.workers)
