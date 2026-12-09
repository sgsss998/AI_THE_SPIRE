"""Probe shapes and masked forward decisions on an existing episode without training a model."""
from importlib import import_module
import ast,json,os,subprocess,sys
from pathlib import Path
import numpy as np
from . import runtime

def previous(repo):
    path=repo/'src/env/sts_env.py'
    trainer=repo/'scripts/train_rl.py'
    tree=ast.parse(path.read_text());call=ast.parse(trainer.read_text())
    ctor=next(f for c in tree.body if isinstance(c,ast.ClassDef) and c.name=='StsEnvironment' for f in c.body if isinstance(f,ast.FunctionDef) and f.name=='__init__')
    args=ctor.args;defaults={a.arg:ast.literal_eval(d) for a,d in zip(args.args[-len(args.defaults):],args.defaults,strict=True) if a.arg=='mode'}
    mode=defaults['mode'];calls=[n for n in ast.walk(call) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='StsEnvWrapper']
    assert len(calls)==1 and 'mode' not in {kw.arg for kw in calls[0].keywords}
    expression="from src.core.action import ACTION_SPACE_SIZE;from src.training.encoder import StateEncoder;print(ACTION_SPACE_SIZE,StateEncoder(mode=%r).get_output_dim())"%mode
    env=dict(os.environ);env.pop('PYTHONPATH',None)
    result=subprocess.run([sys.executable,'-B','-c',expression],cwd=repo,env=env,text=True,capture_output=True,check=True)
    actions,states=map(int,result.stdout.split()[-2:])
    return dict(mode=mode,states=states,actions=actions,launcher_sha=runtime.campaign.sha(trainer),environment_sha=runtime.campaign.sha(path))

def inspect(name):
    root=runtime.campaign.HERE.parents[1];m=import_module(name)
    job=runtime.campaign.read(runtime.campaign.RUNS/'discovery-courier-200-v77-audited'/'manifest.json')['jobs'][0]
    cfg=job['process_rng'];s=m.make_session(m.make_engine(process_words=cfg['initial_words'],purchase_sound=cfg['shop_pitch']))
    with runtime.geometry.for_runtime(m):shape=runtime.geometry.describe(m.interface_signature())
    weights=np.linspace(-0.01,0.01,shape.width,dtype=np.float32);actions=np.arange(shape.actions,dtype=np.float32);f=s.reset(job['seed'])
    examples=[]
    for _ in range(3):
        x=np.asarray(f.state.vector,dtype=np.float32);mask=np.asarray(f.policy_mask,dtype=bool)
        assert x.shape==(3445,) and mask.shape==(224,) and mask.any() and np.isfinite(x).all()
        scores=actions*np.dot(x,weights);a=int(np.argmax(np.where(mask,scores,-np.inf)))
        assert f.supported_actions[a];examples.append(dict(page=f.page,legal=int(mask.sum()),choice=a))
        f=s.step(a,frame_id=f.frame_id,action_version=f.action_version)
    legacy={}
    for short,folder in [('local_v7','AI_THE_SPIRE_验证开发_v7'),('release_repository','AI_THE_SPIRE_R7_GitHub')]:
        repo=root.parent/folder
        if repo.is_dir():legacy[short]=previous(repo)
    import sts_env
    core=dict(states=sts_env.OBS_SIZE,actions=sts_env.N_ACTIONS)
    return dict(edition=name,seed=job['seed'],wide=[shape.width,shape.actions],forward_only=examples,legacy=legacy,native_gym_core=core,
                legacy_directly_compatible=all((v['states'],v['actions'])==(shape.width,shape.actions) for v in [core,*legacy.values()]),parameter_updates=0)
if __name__=='__main__':
    from argparse import ArgumentParser
    p=ArgumentParser();p.add_argument('--edition',default=runtime.DEFAULT);a=p.parse_args();print(json.dumps(inspect(a.edition),ensure_ascii=False,indent=2))
