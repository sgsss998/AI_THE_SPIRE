"""Require the public per-episode process ledger to match the predeclared independent process."""
from argparse import ArgumentParser,REMAINDER
from pathlib import Path
import gzip
import json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import gate,geometry,register,campaign,fixed_evidence
from ....seven_runner import register as prior

def check_process(row,job):
    r=row['process_rng'];p=job['process_rng']
    if r.get('source')!=p.get('source') or r.get('game_seed')!=job['seed'] or r.get('seed_only_exact_original') is not False or r.get('fixture_unknown') is not False:
        raise ValueError('Run identity or RNG source does not match its prior registration')
    if r.get('process_initial_words')!=p.get('initial_words'):raise ValueError('Different reserved process RNG')
    if r['source']=='synthetic_process':
        if type(p.get('shop_pitch')) is not bool or r.get('audible_purchase')!=p['shop_pitch']:raise ValueError('Unregistered purchase sound mode')
        gate.process.vector(p['initial_words'],p['shop_pitch'])
    elif r['source']!='recorded_original' or p['initial_words'] is not None or r.get('audible_purchase') is not None:raise ValueError('Missing original source classification')

def verify_episode(row,job,shape):
    gate.verify_episode(row,job,shape)
    if geometry.tail(shape.version) is not None:check_process(row,job)
    return {name.split('/',1)[0] for name in row['scene_counts']}

def development_inputs(root,reports,signature):
    checked=0
    for ref in reports:
        result_path=gate.old.old.artifact(root,ref);report=campaign.files.read(result_path)
        plan=campaign.files.read(result_path.parent/'manifest.json')
        if plan['environment']['interface']!=signature:continue
        jobs=plan['jobs']
        if campaign.process_jobs(jobs,plan['process_master'])!=jobs:raise ValueError('Development process registration changed')
        index=0
        for part in sorted(report['shards']):
            with gzip.open(result_path.parent/part,'rt') as stream:
                for line in stream:
                    row=json.loads(line);check_process(row,jobs[index]);index+=1
        if index!=len(jobs):raise ValueError('Development process evidence is incomplete')
        checked+=index
    if not checked:raise ValueError('Missing current development process records')
    return checked

def preflight(root,suite,dossier,stats):
    development=gate.old.old.preflight(root,suite,dossier,stats)
    signature=dossier['environment']['interface']
    if geometry.tail(signature['action_version']) is not None:
        stats['registered_development_processes']=development_inputs(root,dossier['discovery_reports'],signature)
        stats['fixed_process_replays']=fixed_evidence.verify(root,dossier['edition'],signature)
        stats['fixed_process_replays']['continued']=fixed_evidence.verify_continuations(root,signature,stats['fixed_process_replays'])
    return development

_original=bind(gate.old.training,geometry=geometry,verify_episode=verify_episode)
def training(root,suite,dossier,development,freeze,manifest,release_repo,stats):
    if 'fixed_process_replays' in stats:
        seal=campaign.files.read(freeze)
        recorded=seal['gates']['prefreeze']['evidence'].get('fixed_process_replays')
        if recorded!=stats['fixed_process_replays']:raise ValueError('Fixed evidence differs from the prefreeze decision')
        jobs=campaign.files.read(manifest)['jobs']
        expected=campaign.process_jobs(jobs,'frozen-process|'+seal['freeze_id'])
        if jobs!=expected:raise ValueError('Held-out process inputs disagree with original freeze and job indices')
    return _original(root,suite,dossier,development,freeze,manifest,release_repo,stats,native_check=gate.validate_original)
evaluate=bind(gate.old.old.evaluate,training=training,preflight=preflight)
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('mode',choices=('prefreeze','train'))
    p.add_argument('--project',type=Path,default=campaign.files.HERE.parents[1])
    for name in ('suite','dossier','freeze','manifest','release-repo','output'):p.add_argument('--'+name,type=Path,required=name in ('suite','dossier'))
    p.add_argument('--exec-training',nargs=REMAINDER);args=p.parse_args()
    report=evaluate(args.project,args.suite,args.dossier,args.mode,args.freeze,args.manifest,args.release_repo)
    text=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
    if args.output:args.output.write_text(text)
    print(text,end='');raise SystemExit(gate.old.old.dispatch(report,args.exec_training,args.project))
