"""Check masked model inference, checkpoint binding and executable moves at both widths."""
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
import torch
from experiments.sa_calibration_round7.acceptance_wide import trainer
from ....first import write
from . import edition,gym_env
P=Path(__file__).resolve().parent

def run():
    torch.set_num_threads(1)
    names=(edition.panache_parent.__name__,edition.__name__)
    envs=[gym_env.make(name,process_master='panache-development-forward-only') for name in names]
    models=[trainer.freeze_policy(e,31) for e in envs]
    results=[]
    with TemporaryDirectory() as tmp:
        saves=[Path(tmp)/n for n in ('old.zip','new.zip')]
        for model,file in zip(models,saves,strict=True):
            model.save(file)
        obs=[]
        for i,(model,env) in enumerate(zip(models,envs,strict=True)):
            vec,info=env.reset(seed=35)
            obs.append(vec)
            assert vec.shape==(3445+i,) and len(info['action_mask'])==224 and env.action_masks().any()
            if i:assert info['panache_remaining']==0 and vec[-1]==0 and tuple(vec[3439:3445])==info['pending_cauldron']
            clone=trainer.freeze_policy(env,31,saves[i])
            assert trainer.parameters(clone)==trainer.parameters(model)
            try:trainer.freeze_policy(env,31,saves[1-i])
            except ValueError as error:assert 'Checkpoint state/action mapping' in str(error)
            else:raise AssertionError('Cross-width checkpoint was accepted')
            action,_=clone.predict(vec,action_masks=env.action_masks(),deterministic=True)
            assert env.action_masks()[int(action)]
            new,reward,term,trunc,new_info=env.step(int(action))
            assert new.shape==vec.shape and not term and not trunc and not model._n_updates
            results.append(dict(edition=names[i],state_width=len(vec),mask_width=len(info['action_mask']),action=int(action),
                new_page=env.frame.page,update_count=model._n_updates,parameters_sha256=trainer.parameters(model),old_or_new_own_load=True,
                other_width_rejected=True,process=info['process_current'],reward=reward))
        assert np.array_equal(obs[0],obs[1][:-1])
    write(P/'TRAINER.json',dict(tests=results,old_coordinates_preserved=True,optimizer_updates=0))
    print('Both signed policies predicted a legal action, executed it and reloaded. Cross-width loads were rejected.')
if __name__=='__main__':run()
