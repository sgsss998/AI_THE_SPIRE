"""Run a complete recorded development episode and an actual nonempty reversible-map observation through Gym."""
from argparse import ArgumentParser
from pathlib import Path
import numpy as np
import torch
from . import gate,runtime,trainer
from .gym_env import SilentA20
from ..ordinary_pairs.reward_inventory import context
from ..ordinary_pairs.reward_inventory.map_return.integration import verify as reference

def run(edition):
    torch.set_num_threads(1)
    env=SilentA20(edition,process_master='held-development-controls')
    model=trainer.freeze_policy(env,0)
    parameters=trainer.parameters(model)
    old=next(row for row in reference.registered() if row['seed']==4000025)
    opt=dict(process_words=old['initial_words'],shop_pitch=old['shop_pitch'])
    route=next(x['actions'] for x in context.routes() if x['seed']==4000025)
    obs,info=env.reset(seed=4000025,options=opt)
    for a in route+[71,105,171]:
        obs,_,term,trunc,info=env.step(a);assert not term and not trunc
    assert obs[-6:].tolist()==[1,14,20,18,0,0] and env.action_masks().nonzero()[0].tolist()==[110,176]
    assert tuple(obs[3430:3439])==info['process_current'] and info['pending_cauldron']==tuple(obs[-6:])
    raw=env.frame.state.vector;assert np.array_equal(obs,np.asarray(raw))
    chosen,_=model.predict(obs,action_masks=env.action_masks(),deterministic=True)
    mask=env.action_masks().nonzero()[0].tolist();receipt=info
    invalid=next(i for i,x in enumerate(env.action_masks()) if not x);identity=env.frame.frame_id
    try:env.step(invalid)
    except ValueError:pass
    else:raise AssertionError('Illegal action executed')
    assert env.frame.frame_id==identity
    after,reward,term,trunc,info=env.step(int(chosen))
    assert int(chosen) in mask and tuple(after[-6:])==(0,)*6 and not term and not trunc
    case=dict(seed=4000025,preparatory_actions=len(route)+3,observation=[float(x) for x in obs[-6:]],mask=mask,choice=int(chosen),process=receipt['process_current'],next_page=env.frame.page,after=info['pending_cauldron'],reward=reward)
    import gzip,json
    folder=runtime.campaign.RUNS/'discovery-courier-200-v77-audited';j=runtime.campaign.read(folder/'manifest.json')['jobs'][0]
    with gzip.open(folder/'shard-0000.jsonl.gz','rt') as s:old_row=json.loads(s.readline())
    process=j['process_rng'];obs,info=env.reset(seed=j['seed'],options=dict(process_words=process['initial_words'],shop_pitch=process['shop_pitch']))
    for a in old_row['actions']:obs,reward,term,trunc,info=env.step(a)
    assert term and not trunc and not info['action_mask'].any() and info['ending']=='loss' and info['process_rng']==old_row['process_rng']
    try:env.step(110)
    except RuntimeError:pass
    else:raise AssertionError('Dead episode remained playable')
    assert not model._n_updates and trainer.parameters(model)==parameters
    return dict(edition=edition,cauldron=case,checked_complete_development=dict(seed=j['seed'],actions=len(old_row['actions']),original_end=old_row['reason'],gym_end=info['ending']),
                invalid_action_rejected_without_moving=True,post_terminal_rejected=True,optimizer_updates=model._n_updates,parameters_sha256=parameters)
if __name__=='__main__':
    cli=ArgumentParser();cli.add_argument('--edition',default=runtime.DEFAULT);cli.add_argument('--output',type=Path,required=True)
    a=cli.parse_args()
    if a.output.exists():raise ValueError('Choose a fresh control receipt')
    runtime.campaign.write(a.output,run(a.edition))
