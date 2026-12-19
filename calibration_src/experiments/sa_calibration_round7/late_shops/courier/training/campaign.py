"""Resumable signed V70 cohorts with preassigned process RNG and the RETAIN/Sozu policies."""
from argparse import ArgumentParser
from copy import deepcopy
from datetime import datetime,timezone
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from secrets import token_hex
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .... import campaign as files,episode as original_episode
from ....acceptance import runner as base_runner,paired_runner
from ....native_evidence import campaign as witnessed
from ....development_pairs import shop_campaign as old
from ..training import runner,compare,geometry
from ....deep_state.reptomancer_runner import episode as repto
DEFAULT_EDITION='experiments.sa_calibration_round7.courier_process_sales'
HERE=Path(__file__).parent
assignments=old.assignments
ALL=old.trial.__globals__['STRATEGIES']
def words(master,index):
    d=sha256((master+'|job='+str(index)).encode()).digest()
    return list(int.from_bytes(d[i:i+8],'big') for i in (0,8))

def process_jobs(jobs,master):
    return [dict(j,process_rng={'source':'recorded_original','initial_words':None} if j['strategy']=='native_transcript'
        else {'source':'synthetic_process','initial_words':words(master,j['index']),'shop_pitch':True}) for j in jobs]

def manifest(folder,count,cap,env,purpose,replay):
    if purpose!='development-replay' or not replay:raise ValueError('Use the separate holdout registration')
    predecessor=files.RUNS/replay/'manifest.json';src=files.read(predecessor)
    if src['purpose']=='acceptance' or count>len(src['jobs']):raise ValueError('Invalid discovery seed set')
    master=token_hex(32)
    jobs=[dict(index=i,seed=r['seed'],strategy=s) for i,(r,s) in enumerate(zip(src['jobs'][:count],assignments(count),strict=True))]
    data=dict(created=datetime.now(timezone.utc).isoformat(),purpose=purpose,replay_cohort=replay,cap=cap,source_manifest_sha256=files.sha(predecessor),
       environment=env,process_master=master,jobs=process_jobs(jobs,master),verification='Old discovery game seeds, separately registered independent process states and two complete runs')
    files.write(folder/'manifest.json',data);return data

def checked_plays(seed,style,cap,module,checks,engine_config,policy):
    return runner.run(seed,style,cap,module,checks,run_source=policy,engine_config=engine_config)

def trial(seed,style,cap,*,runtime,verify_repeat=True,engine_config,policy=old.play):
    ledgers=[]
    def play(seed,style,cap,module,checks):
        row,trace=checked_plays(seed,style,cap,module,checks,engine_config,policy);ledgers.append(row['process_rng']);return row,trace
    result=bind(original_episode.trial,_run=play,edition_checks=lambda e:e.checks,STRATEGIES=(*ALL,'native_transcript'))(seed,style,cap=cap,runtime=runtime,verify_repeat=verify_repeat)
    if verify_repeat and ledgers[0]!=ledgers[1]:raise ValueError('Unreproducible independent process')
    return result

def transcript(seed,actions,cap,module):
    def prescribed(seed,style,cap,source,checks):
        sequence=iter(actions)
        def select(frame,legal,rng,name,visits):
            a=next(sequence)
            if a not in legal:raise ValueError('Unbound original input')
            return a
        row,trace=bind(repto.run,select=select)(seed,style,cap,source,checks)
        if row['actions']!=actions or next(sequence,None) is not None:raise ValueError('Incomplete native replay')
        return row,trace
    return trial(seed,'native_transcript',cap,runtime=module,engine_config={'original_sources':[]},policy=prescribed)

native_actions=bind(witnessed.native_actions,compare=compare)

def worker(work,edition,cap):
    supplied=work.get('process_rng')
    if not supplied:raise ValueError('Unregistered independent process')
    if work['strategy']=='native_transcript':
        if supplied!={'source':'recorded_original','initial_words':None}:raise ValueError('Old original has no process initial state')
        config={'original_sources':[]}
    else:
        if supplied.get('source')!='synthetic_process':raise ValueError('Missing synthetic process registration')
        config=dict(process_words=supplied['initial_words'],purchase_sound=supplied['shop_pitch'])
    def normal(seed,strategy,cap,*,runtime,verify_repeat=True):return trial(seed,strategy,cap,runtime=runtime,engine_config=config,verify_repeat=verify_repeat)
    func=bind(base_runner.worker,normal_trial=normal,transcript_trial=transcript,transcript_actions=native_actions)
    with geometry.using(import_module(edition).interface_signature()):return func(work,edition,cap)

def environment(edition):
    module=import_module(edition)
    if not hasattr(module,'courier_parent_signature'):return old.environment(edition)
    result=old.environment(module.parent.__name__)
    result['entry']=edition;result['interface']=module.interface_signature().metadata()
    for name in ('candidate.py','session.py','process.cpp','process.py','audit.py','geometry.py','receipts.py','runner.py','campaign.py','compare.py','replay_native.py','gate.py','register.py'):
        path=HERE/name;result['runner_sources'][str(path.relative_to(files.HERE))]=files.sha(path)
    result['policy_revision']+=', independent process words registered per game; original capture states unknown unless measured'
    return result

def main():
    cli=ArgumentParser();cli.add_argument('name');cli.add_argument('--edition',default=DEFAULT_EDITION);cli.add_argument('--count',type=int,required=True)
    cli.add_argument('--cap',type=int,default=2000);cli.add_argument('--workers',type=int,default=3,choices=range(1,17));cli.add_argument('--replay-cohort',default='discovery-r6')
    cli.add_argument('--freeze',type=Path);args=cli.parse_args()
    if not all(x.replace('-','').isalnum() for x in (args.name,args.replay_cohort)) or min(args.count,args.cap)<1 or args.name==args.replay_cohort:cli.error('Invalid campaign name or count')
    args.purpose='development-replay'
    if args.freeze:
        from ....background_native.adjudicate import validate_freeze
        registered=files.RUNS/args.name/'manifest.json'
        if args.count!=10000 or validate_freeze(args.freeze,registered)!=args.edition or files.read(registered)['freeze_sha256']!=files.sha(args.freeze):
            raise ValueError('Independently register the 10000-game frozen holdout first')
        args.purpose='acceptance';args.replay_cohort=None
    return bind(files.execute,worker=worker,environment=environment,new_manifest=manifest)(args)
if __name__=='__main__':main()
