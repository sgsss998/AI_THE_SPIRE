from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile
import json
import pytest
from experiments.sa_calibration_round7.acceptance_wide import gate,register,runtime,trainer

def test_stage_limits_and_slots_cannot_be_lowered():
    suite=gate.base.read(runtime.campaign.HERE/'acceptance/gate_suite.example.json')
    assert gate.suite_check(suite)['acceptance_games']==10000
    altered=deepcopy(suite);altered['minimum_natural_episodes_by_act']['act3']=9
    with pytest.raises(ValueError,match='below'):gate.suite_check(altered)
    altered=deepcopy(suite);altered['native_slots'][1]['index']=12
    with pytest.raises(ValueError,match='indices'):gate.suite_check(altered)

def test_partial_registration_and_unsealed_trainer_refused(tmp_path):
    f=tmp_path/'not-a-freeze';f.write_text('{}');doc=dict(purpose='acceptance',jobs=[],cap=2000,created='test',environment={},input_hashes={},release_commit='0'*40,freeze_sha256=gate.base.hashfile(f))
    with pytest.raises(ValueError,match='10000'):register.validate_plan(doc,dict(release_commit='0'*40,environment={},input_hashes={}),f)
    a=SimpleNamespace(project=tmp_path,suite=f,dossier=f,freeze=f,manifest=f,release_repo=tmp_path)
    with pytest.raises(ValueError,match='Training refused'):trainer.train(a)

def test_current_dimensions_and_semantic_version_required_for_old_weights(tmp_path):
    from experiments.sa_calibration_round7.acceptance_wide.gym_env import SilentA20
    env=SilentA20(runtime.DEFAULT,process_master='development-control')
    name=tmp_path/'old.zip'
    for change in ('no_contract','wrong_width','same_width_other_semantics'):
        binding=trainer.binding(env)
        if change=='wrong_width':binding['signature']['observation_dimension']=3439
        if change=='same_width_other_semantics':binding['signature']['state_sha256']='0'*64
        with ZipFile(name,'w') as out:out.writestr('data',json.dumps({} if change=='no_contract' else dict(sa_binding=binding)))
        with pytest.raises(ValueError,match='Checkpoint state/action'):trainer.freeze_policy(env,0,name)
    name.write_bytes(b'unregistered parameter storage')
    with pytest.raises(ValueError,match='No signed wide'):trainer.freeze_policy(env,0,name)
    env.close()

def test_game_seed_and_independent_words_are_separate():
    from experiments.sa_calibration_round7.acceptance_wide.gym_env import SilentA20
    sample=runtime.campaign.read(runtime.campaign.RUNS/'discovery-courier-200-v77-audited/manifest.json')['jobs'][0]
    seed=sample['seed'];word=sample['process_rng']['initial_words']
    env=SilentA20(runtime.DEFAULT,process_master='test-registered')
    a,first=env.reset(seed=seed,options={'process_words':word})
    b,second=env.reset(seed=seed,options={'process_words':[word[0]^1,word[1]]})
    assert all(a[:3430]==b[:3430]) and any(a[3430:3439]!=b[3430:3439]) and all(a[-6:]==b[-6:])
    assert first['game_seed']==second['game_seed']==seed
    reserved=SilentA20(runtime.DEFAULT,process_master='test-registered',excluded_seeds={seed})
    with pytest.raises(ValueError,match='reserved'):reserved.reset(seed=seed)
    env.close();reserved.close()

def test_complete_registration_shape_using_only_old_discovery_seeds(tmp_path):
    """Structural control only. The genuine training gate separately rejects development seeds."""
    suite_path=runtime.campaign.HERE/'acceptance/gate_suite.example.json'
    by_index={entry['index']:entry['folder'] for entry in gate.base.read(suite_path)['native_slots']}
    old=gate.base.read(runtime.campaign.RUNS/'discovery-mix-10000-v57/manifest.json')['jobs']
    trace=gate.base.read(Path(__file__).with_name('NATIVE_WORKER.json'))['used_job']['native_trace_sha256']
    rows=[]
    for i,(source,policy) in enumerate(zip(old,runtime.process.assignments(10000,by_index),strict=True)):
        job=dict(index=i,seed=source['seed'],strategy=policy)
        if i in by_index:
            job.update(original_folder=by_index[i],native_trace_sha256=trace)
        rows.append(job)
    marker='DEVELOPMENT-SHAPE-CONTROL'
    rows=runtime.process.process_jobs(rows,'frozen-process|'+marker)
    tmp_marker=tmp_path/'temporary-marker';tmp_marker.write_text(marker)
    inputs={'trainer-control':'1'*64,'native-control':'2'*64}
    env=dict(trainer_project_inputs={'trainer-control':inputs['trainer-control']},native_project_inputs={'native-control':inputs['native-control']})
    identity=dict(environment=env,release_commit='0'*40,input_hashes=inputs)
    descriptor=dict(**identity,freeze_id=marker,suite=str(suite_path.relative_to(runtime.campaign.HERE.parents[1])),
                    suite_sha256=gate.base.hashfile(suite_path))
    plan=dict(**identity,created='unit test',purpose='acceptance',cap=2000,freeze_sha256=gate.base.hashfile(tmp_marker),jobs=rows)
    register.validate_plan(plan,descriptor,tmp_marker)
    with pytest.raises(ValueError,match='original game inputs'):
        register.frozen_sources(dict(descriptor,input_hashes={'trainer-control':inputs['trainer-control']}))
    rows[3333]['original_folder']=rows[0]['original_folder']
    with pytest.raises(ValueError,match='preregistered original'):register.validate_plan(plan,descriptor,tmp_marker)
    rows[3333]['original_folder']=by_index[3333]
    rows[9998]['process_rng']['initial_words'][1]^=1
    with pytest.raises(ValueError,match='random words'):register.validate_plan(plan,descriptor,tmp_marker)
