"""The 3652-field preflight, held-out registration and evidence-gated execution entry."""
from argparse import ArgumentParser
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from experiments.sa_calibration_round7.acceptance_wide import gate as old,register as registrations,run as execution,native as original
from experiments.sa_calibration_round7.native_evidence import gate as witnessed
from . import campaign as runtime,fixed,geometry,native_compare as compare
base=old.base
req=old.req
suite_check=old.suite_check
native_check=bind(witnessed.validate_original,compare=compare)
process_episode=bind(old.admission.gate.verify_episode,geometry=geometry)
def episode(row,job,shape):
    req((shape.width,shape.actions)==(3652,224),'Expected 3652 states and 224 actions')
    process_episode(row,job,shape)
    req(runtime.receipt(row,job)==row.get('audited_process_sha256'),'Incorrect physical decision owner receipt')
    return {k.split('/',1)[0] for k in row['scene_counts']}

def history_oracles(root,name,ref):
    path=base.artifact(root,ref)
    with TemporaryDirectory() as temp,geometry.for_runtime(import_module(name)):
        to=Path(temp)/'proof.json'
        bind(old.oracles.run,geometry=geometry)(name,to)
        proof=base.read(to)
    req(base.same(base.read(path),proof) and proof['candidate']==name and proof['geometry']==[3652,224]
        and proof['historical_bugs_caught']==3 and proof['candidate_issues']==0,'Historical cases failed on the 3652-field version')
    from ....panache.wide import verify as paired,original_pair as native_pair
    from .. import pair as daggers
    module=import_module(name)
    with TemporaryDirectory() as temp:
        target=Path(temp)
        def save(path,record):runtime.files.write(target/path.name,record)
        bind(paired.run,edition=module.card_parent,write=save)()
        bind(native_pair.run,edition=module,write=save)()
        daggers.compare(module,target/'daggers.json')
        collision=base.read(target/'MODEL.json')
        native_data=base.read(target/'ORIGINAL_PAIR.json')
        req(collision['new_signature']==module.card_parent.interface_signature().metadata() and collision['changed_coordinates']==[3445],
            'The selected edition did not distinguish the observed Panache counterexample')
        req(native_data['differences']==0 and len(native_data['steps'])==7,'Selected edition disagrees with the controlled original')
        dag=base.read(target/'daggers.json')
        req(dag['candidate']==module.interface_signature().metadata() and dag['initial_deck_equal']
            and all(not case['old_changes'] and case['new_changes'] for case in dag['pairs'].values()),
            'Selected edition lost the identical-input, different-damage counterexample')
    return dict(historical_bugs_caught=3,candidate_issues=0,sha256=base.hashfile(path),
                additional_panache_collision=True,panache_original_field_groups=native_data['tested'],
                additional_card_instance_collision=True,dagger_original_commands=sum(len(r['steps'])-1 for r in dag['original']))
audit_proxy=SimpleNamespace(audited=SimpleNamespace(environment=runtime.environment),process=runtime.process,receipt=runtime.receipt)
development=bind(old.development,runtime=audit_proxy)
preflight=bind(old.preflight,runtime=runtime,development=development,history_oracles=history_oracles,fixed=fixed)
def training(root,suite,dossier,development,freeze,manifest,release_repo,stats):
    source=base.read(freeze)['gates']['prefreeze']['evidence']
    for key in ('current_development_processes','retained_counterexamples','fixed_process_replays'):
        req(source.get(key)==stats[key],'Pre-freeze evidence changed: '+key)
    validate_plan(base.read(manifest),base.read(freeze),freeze)
    with geometry.for_runtime(import_module(dossier['edition'])):
        return bind(old.seven.training,geometry=geometry,verify_episode=episode)(root,suite,dossier,development,
              freeze,manifest,release_repo,stats,native_check=native_check)
evaluate=bind(base.evaluate,parse_suite=suite_check,preflight=preflight,training=training)
gate=SimpleNamespace(base=base,req=req,compare=compare,suite_check=suite_check,evaluate=evaluate)
jobs=bind(registrations.jobs,runtime=runtime)
validate_plan=bind(registrations.validate_plan,gate=gate,runtime=runtime)
seal=bind(registrations.seal,runtime=runtime,gate=gate)
register=bind(registrations.register,runtime=runtime,gate=gate,jobs=jobs,validate_plan=validate_plan)
registry=SimpleNamespace(validate_plan=validate_plan)
run=bind(execution.run,gate=gate,register=registry,runtime=runtime)
compare_new=bind(original.compare,gate=gate,register=registry,runtime=runtime)
if __name__=='__main__':
    a=ArgumentParser();a.add_argument('mode',choices=('prefreeze','train','seal','register','run','compare'))
    for k in ('suite','dossier','freeze','manifest','release','mapping','folder','output'):a.add_argument('--'+k,type=Path)
    a.add_argument('--workers',type=int,default=1);a.add_argument('--cap',type=int,default=2000);a.add_argument('--commit');n=a.parse_args()
    root=runtime.files.HERE.parents[1]
    needed={'prefreeze':'suite dossier','train':'suite dossier freeze manifest release','seal':'suite dossier release commit mapping freeze',
            'register':'suite freeze folder','run':'freeze manifest','compare':'folder freeze manifest'}
    if not all(getattr(n,k) for k in needed[n.mode].split()):a.error('Missing required inputs: '+needed[n.mode])
    if n.mode in ('prefreeze','train'):
        report=evaluate(root,n.suite,n.dossier,n.mode,n.freeze,n.manifest,n.release)
        text=json.dumps(report,indent=2,ensure_ascii=False)
        if n.output:n.output.write_text(text+'\n')
        print(text);raise SystemExit(base.dispatch(report,None,root))
    elif n.mode=='seal':seal(root,n.suite,n.dossier,n.release,n.commit,n.mapping,n.freeze)
    elif n.mode=='register':register(root,n.suite,n.freeze,n.folder,n.cap)
    elif n.mode=='run':run(n.freeze,n.manifest,n.workers)
    else:print(compare_new(n.folder,n.freeze,n.manifest))
