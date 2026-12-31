"""Round-trip both policy sizes and reject either policy against the other game's observation contract."""
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np
import torch
from experiments.sa_calibration_round7.acceptance_wide import trainer
from experiments.sa_calibration_round7 import panache_relics_and_encounters as v81
from ...panache.wide import gym_env as legacy
from ....first import write
from . import edition,gym_env

def run(module=edition,old_module=v81,output=None):
    torch.set_num_threads(1)
    key='card-instance-forward-check'
    environments=[legacy.make(old_module.__name__,process_master=key),gym_env.InstanceGym(module,process_master=key)]
    policies=[trainer.freeze_policy(env,35) for env in environments]
    rows=[];obs=[]
    with TemporaryDirectory() as tmp:
        files=[Path(tmp)/'old.zip',Path(tmp)/'new.zip']
        for model,path in zip(policies,files,strict=True):model.save(path)
        for i,env in enumerate(environments):
            initial,info=env.reset(seed=35);obs.append(initial)
            loaded=trainer.freeze_policy(env,35,files[i])
            assert trainer.parameters(loaded)==trainer.parameters(policies[i])
            try:trainer.freeze_policy(env,35,files[1-i])
            except ValueError as err:
                error=str(err);assert 'Checkpoint state/action mapping' in error
            else:raise AssertionError('Wrong-width checkpoint loaded')
            a,_=loaded.predict(initial,action_masks=env.action_masks(),deterministic=True)
            assert env.action_masks()[int(a)]
            after,reward,done,truncated,data=env.step(int(a))
            assert initial.shape==after.shape and not done and not truncated and loaded._n_updates==0
            rows.append(dict(state_width=len(initial),action_count=len(info['action_mask']),legal_action=int(a),signature=env.signature.metadata(),
                 parameters_sha256=trainer.parameters(loaded),own_reload=True,other_width_error=error,
                 reward=reward,optimizer_updates=loaded._n_updates))
        assert np.array_equal(obs[0],obs[1][:3446]) and not obs[1][3446:].any()
    write(output or edition.HERE/'TRAINER.json',dict(rows=rows,same_old_coordinates=True,zero_training_updates=True))
    print('S3446 and S3652 checkpoint bindings, masks, and moves both verified',flush=True)

if __name__=='__main__':run()
