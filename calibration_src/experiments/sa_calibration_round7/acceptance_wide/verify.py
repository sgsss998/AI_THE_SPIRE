"""Development evidence only, using previously recorded seeds; no holdout plan or original is created."""
from copy import deepcopy
import gzip,json
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from . import compatibility,fixed,gate,register,runtime

def rejected(fn):
    try:fn()
    except (OSError,ValueError,KeyError,TypeError,IndexError,AssertionError) as exc:return str(exc)
    raise AssertionError('Invalid evidence was accepted')

def run():
    files=runtime.campaign;project=files.HERE.parents[1];name=runtime.DEFAULT;module=import_module(name);sig=module.interface_signature().metadata()
    cohort=files.RUNS/'discovery-courier-200-v77-audited';plan=files.read(cohort/'manifest.json')
    def ref(f):return dict(path=str(f.relative_to(project)),sha256=files.sha(f))
    details=gate.development(project,name,[ref(cohort/'RESULT.json')])
    archive=fixed.verify(project,name,sig);continuation=fixed.evidence.verify_continuations(project,sig,archive)
    rejections={'incomplete_fixed_menus':rejected(lambda:fixed.require_clean(project,sig,archive))}
    stored={}
    for f in sorted(cohort.glob('shard-*.jsonl.gz')):
        with gzip.open(f,'rt') as stream:
            for line in stream:
                row=json.loads(line);stored[row['seed']]=row
    seed=next(j['seed'] for j in plan['jobs'] if stored[j['seed']]['created_sessions']>1)
    job=next(j for j in plan['jobs'] if j['seed']==seed)
    ix,data=runtime.worker(job,name,2000);witness=json.loads(data);base=stored[seed]
    assert ix==job['index'] and witness['trace_sha256']==base['trace_sha256'] and witness['process_rng']==base['process_rng']
    with runtime.geometry.for_runtime(module):
        shape=runtime.geometry.describe(module.interface_signature())
        acts=gate.episode(witness,job,shape)
        for problem,alter in [('no_audited_owner',dict(created_sessions=0)),('trace_reassigned',dict(audited_process_sha256='0'*64)),('incomplete_menu',dict(incomplete_action_sets=1)),('unsupported_end',dict(reason='unsupported')),('swapped_parent',dict(model_interface=dict(witness['model_interface'],observation=3439))),('unreviewed_result',dict(first_semantic={'kind':'unknown'}))]:
            changed=dict(witness,**alter)
            rejections[problem]=rejected(lambda:gate.episode(changed,job,shape))
        other=deepcopy(job);other['process_rng']['initial_words'][0]^=1
        rejections['changed_registered_random_words']=rejected(lambda:gate.episode(witness,other,shape))
    oracles=gate.history_oracles(project,name,ref(files.HERE/'oracles/V77.json'))
    docs=files.HERE/'acceptance/gate_suite.example.json';setup=files.read(docs);gate.suite_check(setup)
    bad=deepcopy(setup);bad['minimum_natural_episodes_by_act']['act2']=1
    rejections['lowered_act2_minimum']=rejected(lambda:gate.suite_check(bad))
    bad=deepcopy(setup);bad['native_slots'][1]['index']=4000
    rejections['changed_original_slot']=rejected(lambda:gate.suite_check(bad))
    native=[]
    for i in range(1,6):
        short=f'random0{i}';folder=files.HERE/'background_native/development'/short/'recording'
        expected=files.read(files.HERE/'development_pairs/v77/originals'/short/'COMPARISON.json')
        measured=gate.compare.adjudicate(folder,name)
        assert gate.base.same(expected,measured) and measured['first_problem'] is None and measured['passing_in_measured_scope'] and measured['naturally_replayed']
        native.append(dict(label=short,seed=measured['seed'],inputs=measured['checked_original_inputs'],group_checks=measured['field_group_checks'],journal_sha256=measured['journal_sha256']))
    with TemporaryDirectory() as temp:
        tmp=Path(temp);bad=tmp/'dossier.json';files.write(bad,{})
        missing=gate.evaluate(project,docs,bad,'train')
        assert not missing['ready_to_freeze'] and not missing['training_allowed']
        rejections['missing_dossier']=missing['blockers']
        new=tmp/'would-freeze.json'
        rejections['no_freeze_on_failed_preflight']=rejected(lambda:register.seal(project,docs,bad,None,None,None,new))
        assert not new.exists()
        partial=dict(purpose='acceptance',cap=2000,environment={},input_hashes={},created='2025-01-01T00:00:00Z',release_commit='0'*40,freeze_sha256=files.sha(bad),jobs=[job])
        spec=dict(input_hashes={},release_commit='0'*40,environment={})
        rejections['partial_manifest']=rejected(lambda:register.validate_plan(partial,spec,bad))
        rejections['unknown_manifest_field']=rejected(lambda:register.validate_plan(dict(partial,extra=1),spec,bad))
    summary=dict(edition=name,state_sha256=sig['state_sha256'],development=details,known=oracles,fixed=archive,continued=continuation,native=native,
        audited_replay=dict(seed=seed,index=ix,policy=job['strategy'],sessions=witness['created_sessions'],trace=witness['trace_sha256'],receipt=witness['audited_process_sha256'],reached=sorted(acts)),negative_tests=rejections,
        compatibility=compatibility.inspect(name),formal_freeze_created=False,formal_seeds_drawn=0,training_started=False)
    files.write(runtime.HERE/'VERIFIED.json',summary)
    print(details,continuation,len(rejections),flush=True)
if __name__=='__main__':run()
