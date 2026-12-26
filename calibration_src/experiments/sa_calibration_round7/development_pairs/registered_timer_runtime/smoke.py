from concurrent.futures import ProcessPoolExecutor
from importlib import import_module
from multiprocessing import get_context
import json
from . import campaign,geometry,gym_env
from ..registered_bell_hand_and_rewards import campaign as parent
from ..registered_exploder_timer import edition

def run():
    registry=parent.files.read(parent.files.RUNS/'discovery-courier-200-v76/manifest.json')
    job=registry['jobs'][0];name=edition.__name__
    with ProcessPoolExecutor(1,mp_context=get_context('spawn')) as pool:
        i,raw=pool.submit(campaign.worker,job,name,2000).result()
    t=json.loads(raw);assert i==job['index'] and t['determinism']['matched'] and t['reason']=='loss'
    assert t['audited_process_sha256']==campaign.receipt(t,job)
    env=gym_env.make(name,process_master='registered-timer-smoke')
    obs,info=env.reset(seed=123)
    assert obs.shape==(3657,) and env.action_space.n==224
    mask=env.action_masks()
    action=next(i for i,on in enumerate(mask) if on)
    following=env.step(action)[0]
    assert following.shape==obs.shape and env.observation_space.contains(following)
    env.close()
    campaign.files.write(campaign.HERE/'SMOKE.json',dict(signature=edition.interface_signature().state_sha256,
        geometry=[3657,224],episode=job['index'],seed=job['seed'],terminal=t['reason'],decisions=len(t['actions']),
        deterministic=t['determinism'],process=t['audited_process_sha256'],gym_reset_and_step=True))
if __name__=='__main__':run()
