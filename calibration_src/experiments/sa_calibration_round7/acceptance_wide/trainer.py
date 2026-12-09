"""A masked PPO forward probe for development and a separate evidence-gated optimizer entry."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib import import_module, metadata
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile,BadZipFile
from tempfile import NamedTemporaryFile
import os
from . import gate,runtime

def load_environment(edition, *, process_master, excluded_seeds=()):
    """Use the Gym adapter owned by the selected edition when it provides one."""
    module = import_module(edition)
    signature = module.interface_signature()
    options = dict(process_master=process_master, excluded_seeds=excluded_seeds)
    factory = getattr(module, 'SilentA20', None)
    if factory is None:
        from .gym_env import SilentA20
        env = SilentA20(edition, **options)
    else:
        env = factory(**options)
    try:
        signature.assert_matches(env.signature.metadata())
        width, = env.observation_space.shape
        signature.assert_model_dimensions(width, int(env.action_space.n))
    except Exception:
        env.close()
        raise
    return env

def versions():
    req=runtime.HERE/'requirements.txt'
    wanted=dict(line.split('==',1) for line in req.read_text().splitlines() if line.strip())
    actual={pkg:metadata.version(pkg) for pkg in wanted}
    if actual!=wanted:raise ValueError(f'Training library versions differ: {actual}')
    return actual

def binding(env):
    return dict(schema='r7-silent-a20-masked-ppo-v1',signature=env.signature.metadata(),algorithm='MaskablePPO',libraries=versions())

def freeze_policy(env,seed,saved=None):
    from sb3_contrib import MaskablePPO
    expected=binding(env)
    if saved is not None:
        try:
            with ZipFile(saved) as archive:data=json.loads(archive.read('data'))
        except (BadZipFile,KeyError,json.JSONDecodeError) as err:
            raise ValueError('No signed wide policy metadata; this checkpoint cannot be resumed') from err
        if data.get('sa_binding')!=expected:raise ValueError('Checkpoint state/action mapping or software changed; train a new policy')
        model=MaskablePPO.load(saved,env=env,device='cpu')
    else:
        model=MaskablePPO('MlpPolicy',env,device='cpu',seed=seed,verbose=0)
        model.sa_binding=expected
    if model.observation_space!=env.observation_space or model.action_space!=env.action_space:raise ValueError('Checkpoint network dimensions differ')
    return model

def parameters(model):
    h=sha256()
    for name,tensor in sorted(model.policy.state_dict().items()):
        h.update(name.encode());h.update(tensor.detach().cpu().numpy().tobytes())
    return h.hexdigest()

def probe(edition,cohort,index):
    import numpy as np
    import torch
    torch.set_num_threads(1)
    meta=runtime.campaign.read(runtime.campaign.RUNS/cohort/'manifest.json')
    if meta.get('purpose')!='development-replay':raise ValueError('A registered development seed is required for a dry run')
    job=meta['jobs'][index];process=job['process_rng']
    if process['source']!='synthetic_process':raise ValueError('Choose an existing development process')
    env=load_environment(edition,process_master='wide-development-inference-control')
    options=dict(process_words=process['initial_words'],shop_pitch=process['shop_pitch'])
    obs,info=env.reset(seed=job['seed'],options=options);mask=env.action_masks()
    model=freeze_policy(env,0)
    before=parameters(model);action,_=model.predict(obs,action_masks=mask,deterministic=True)
    assert mask[int(action)] and info['action_mask'].shape==(env.action_space.n,) and env.observation_space.contains(obs)
    next_obs,reward,terminated,truncated,after=env.step(int(action))
    stable=parameters(model)
    assert before==stable and not model.num_timesteps and env.observation_space.contains(next_obs)
    # Demonstrate the same public interface and the marked checkpoint through the trainer's load path.
    with TemporaryDirectory() as t:
        file=Path(t)/'control.zip';model.save(file)
        loaded=freeze_policy(env,0,file)
        assert parameters(loaded)==before
        other,other_info=env.reset(seed=job['seed'],options=options)
        assert np.array_equal(obs,other) and np.array_equal(mask,other_info['action_mask'])
        chosen,_=loaded.predict(other,action_masks=env.action_masks(),deterministic=True)
        repeated=env.step(int(chosen))
        assert int(chosen)==int(action) and np.array_equal(next_obs,repeated[0]) and repeated[1:4]==(reward,terminated,truncated)
    log=dict(edition=edition,interface=env.signature.metadata(),versions=versions(),game_seed=job['seed'],process_words=process['initial_words'],
             before_process=info['process_current'],after_process=after['process_current'],before_cauldron=info['pending_cauldron'],after_cauldron=after['pending_cauldron'],
             observation_sha256=sha256(obs.tobytes()).hexdigest(),legal=np.flatnonzero(mask).tolist(),selected=int(action),reward=reward,terminated=terminated,truncated=truncated,
             following_sha256=sha256(next_obs.tobytes()).hexdigest(),following_legal=np.flatnonzero(after['action_mask']).tolist(),
             parameters_before=before,parameters_after=stable,round_trip=True,optimizer_updates=model._n_updates)
    env.close();return log

def train(args):
    # All data collection and optimizer construction comes after a fresh signed gate.
    decision=gate.evaluate(args.project,args.suite,args.dossier,'train',args.freeze,args.manifest,args.release_repo)
    if not decision['training_allowed']:raise ValueError('Training refused: '+str(decision['blockers']))
    files=runtime.campaign;name=files.read(args.freeze)['edition']
    if args.output.exists() or args.output.suffix!='.zip':raise ValueError('Choose a new .zip checkpoint path')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    plan=files.read(args.manifest)
    env=load_environment(name,process_master=args.process_master,excluded_seeds={gate.base.u64(j['seed']) for j in plan['jobs']})
    try:
        model=freeze_policy(env,args.policy_seed,args.resume)
        model.learn(total_timesteps=args.timesteps,use_masking=True,reset_num_timesteps=args.resume is None)
        with NamedTemporaryFile(dir=args.output.parent,suffix='.zip') as temporary:
            model.save(temporary.name)
            os.link(temporary.name,args.output)
    finally:env.close()

if __name__=='__main__':
    cli=ArgumentParser(description=__doc__);sub=cli.add_subparsers(required=True,dest='mode')
    p=sub.add_parser('probe');p.add_argument('--edition',default=runtime.DEFAULT);p.add_argument('--cohort',default='discovery-courier-200-v77-audited');p.add_argument('--index',type=int,default=0);p.add_argument('--output',type=Path)
    t=sub.add_parser('train');t.add_argument('--project',type=Path,default=runtime.campaign.HERE.parents[1])
    for item in ('suite','dossier','freeze','manifest','release-repo','output'):t.add_argument('--'+item,type=Path,required=True)
    t.add_argument('--resume',type=Path);t.add_argument('--timesteps',type=int,required=True);t.add_argument('--process-master',required=True);t.add_argument('--policy-seed',type=int,default=0)
    a=cli.parse_args()
    if a.mode=='probe':
        data=probe(a.edition,a.cohort,a.index);print(json.dumps(data,ensure_ascii=False))
        if a.output:
            if a.output.exists():raise ValueError('Choose a new probe output path')
            runtime.campaign.write(a.output,data)
    else:
        if a.timesteps<=0 or a.output.suffix!='.zip':cli.error('Positive step count and .zip output required')
        train(a)
