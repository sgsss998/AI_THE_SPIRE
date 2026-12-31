"""Verify the 3445/224 release without changing the legacy gate or its selected parent."""
from argparse import ArgumentParser,REMAINDER
import gzip,json
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..acceptance import gate as base
from ..seven_runner import gate as seven
from ..native_evidence import gate as witnessed
from ..late_shops.courier.training import admission
from ..development_pairs.v78 import retail_names as compare
from ..development_pairs.native_events import oracles
from . import fixed,runtime

req=base.require
geometry=runtime.geometry
native_check=bind(witnessed.validate_original,compare=compare)
process_episode=bind(admission.gate.verify_episode,geometry=geometry)
def suite_check(s):
    s=base.parse_suite(s)
    req({slot['index'] for slot in s['native_slots']}=={0,3333,9999},'Wrong preassigned native indices')
    minimum=s['minimum_natural_episodes_by_act']
    req(all(minimum[k]>=v for k,v in dict(act1=10,act2=10,act3=10,act4=1).items()),'Natural stage threshold below the signed engineering minimum')
    return s

def episode(row,job,shape):
    req(shape.width==3445 and shape.actions==224,'Wrong state or action geometry')
    process_episode(row,job,shape)
    req(runtime.receipt(row,job)==row.get('audited_process_sha256'),'Audited session receipt is missing or changed')
    return {k.split('/',1)[0] for k in row['scene_counts']}

def history_oracles(root,name,ref):
    pinned=base.artifact(root,ref);stored=base.read(pinned)
    module=import_module(name)
    with TemporaryDirectory() as tmp,geometry.for_runtime(module):
        target=Path(tmp)/'replayed.json'
        bind(oracles.run,geometry=geometry)(name,target)
        req(base.same(stored,base.read(target)),'Known cases no longer replay identically')
    req(stored['candidate']==name and stored['geometry']==[3445,224] and stored['historical_bugs_caught']==3 and stored['candidate_issues']==0,'Known S/A counterexamples failed')
    return dict(historical_bugs_caught=3,candidate_issues=0,sha256=base.hashfile(pinned))

def development(root,name,refs):
    signed=runtime.audited.environment(name);checked=0;multiple=0
    for ref in refs:
        path=base.artifact(root,ref);report=base.read(path);plan=base.read(path.parent/'manifest.json')
        if plan['environment']['interface']!=signed['interface']:continue
        req(plan['environment']['entry']==name and all(plan['environment']['runner_sources'].get(k)==v for k,v in signed['runner_sources'].items()),'Different decision-owning worker on a current development run')
        jobs=plan['jobs'];req(runtime.process.process_jobs(jobs,plan['process_master'])==jobs,'Unregistered development process inputs')
        index=0
        for shard,digest in sorted(report['shards'].items()):
            part=base.artifact(path.parent,dict(path=shard,sha256=digest))
            with gzip.open(part,'rt') as stream:
                for line in stream:
                    row=json.loads(line);job=jobs[index]
                    req((index,row['seed'],row['strategy'])==(job['index'],job['seed'],job['strategy']),'Development row differs from its job')
                    runtime.receipt(row,job);multiple+=row['created_sessions']>1;index+=1
        req(index==len(jobs)==report['completed'],'Incomplete current development proof');checked+=index
    req(checked>0,'Missing current audited episodes')
    return dict(episodes=checked,multi_session_episodes=multiple)

def preflight(root,suite,dossier,stats):
    seed_history=base.preflight(root,suite,dossier,stats)
    name=dossier['edition'];sig=dossier['environment']['interface']
    req(dossier['environment']==runtime.environment(name),'Frozen-run tools, model or declared parent changed')
    stats['current_development_processes']=development(root,name,dossier['discovery_reports'])
    stats['retained_counterexamples']=history_oracles(root,name,dossier['wide_oracle_report'])
    result=fixed.verify(root,name,sig);stats['fixed_process_replays']=result
    result['continued']=fixed.require_clean(root,sig,result)
    return seed_history

def training(root,suite,dossier,development,freeze,manifest,release_repo,stats):
    signed=base.read(freeze);saved=signed['gates']['prefreeze']['evidence']
    for key in ('current_development_processes','retained_counterexamples','fixed_process_replays'):
        req(saved.get(key)==stats[key],'Pre-freeze evidence changed: '+key)
    from .register import validate_plan
    validate_plan(base.read(manifest),signed,freeze)
    module=import_module(dossier['edition'])
    with geometry.for_runtime(module):
        return bind(seven.training,geometry=geometry,verify_episode=episode)(root,suite,dossier,development,freeze,manifest,release_repo,stats,native_check=native_check)

evaluate=bind(base.evaluate,parse_suite=suite_check,preflight=preflight,training=training)
if __name__=='__main__':
    parser=ArgumentParser();parser.add_argument('mode',choices=['prefreeze','train'])
    parser.add_argument('--project',type=Path,default=runtime.campaign.HERE.parents[1])
    for name in ('suite','dossier','freeze','manifest','release-repo','output'):parser.add_argument('--'+name,type=Path,required=name in ('suite','dossier'))
    parser.add_argument('--exec-training',nargs=REMAINDER)
    a=parser.parse_args();report=evaluate(a.project,a.suite,a.dossier,a.mode,a.freeze,a.manifest,a.release_repo)
    text=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
    if a.output:a.output.write_text(text)
    print(text,end='');raise SystemExit(base.dispatch(report,a.exec_training,a.project))
