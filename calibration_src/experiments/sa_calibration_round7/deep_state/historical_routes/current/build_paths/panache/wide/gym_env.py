"""Route 3445 policies to the established Gym or expose the independent 3446 model."""
from importlib import import_module
import gymnasium as gym
import numpy as np
from experiments.sa_calibration_round7.acceptance_wide.gym_env import SilentA20 as OriginalGym
from . import compose

class CountdownGym(gym.Wrapper):
    def __init__(self,module,parent,options):
        expected=compose.wrap(parent).interface_signature()
        if module.interface_signature()!=expected:
            raise ValueError('Unknown Panache runtime or source hash')
        super().__init__(OriginalGym(parent.__name__,**options))
        self.module=module
        self.signature=expected
        self.observation_space=gym.spaces.Box(-np.inf,np.inf,shape=(3446,),dtype=np.float32)
        self.frame=None
    def append(self,parent_obs,info):
        old=self.env.frame
        self.frame=compose.project(self.env.engine,old)
        if self.module.checks.audit_frame(self.frame) or self.frame.policy_mask!=old.policy_mask:
            raise ValueError('Invalid Panache decision for the physical parent')
        obs=np.asarray(self.frame.state.vector,dtype=np.float32)
        if obs.shape!=(3446,) or not np.array_equal(obs[:3445],parent_obs) or not self.observation_space.contains(obs):
            raise ValueError('Panache projection changed a legacy observation')
        return obs,dict(info,panache_remaining=int(obs[3445]))
    def reset(self,*,seed=None,options=None):
        obs,info=self.env.reset(seed=seed,options=options)
        return self.append(obs,info)
    def step(self,action):
        obs,reward,terminal,truncated,info=self.env.step(action)
        new,data=self.append(obs,info)
        return new,reward,terminal,truncated,data
    def action_masks(self):
        return self.env.action_masks()

def make(edition,*,process_master,excluded_seeds=()):
    module=import_module(edition)
    options=dict(process_master=process_master,excluded_seeds=excluded_seeds)
    if module.interface_signature().observation_dimension==3445:
        return OriginalGym(edition,**options)
    parent=getattr(module,'panache_parent',None)
    if parent is None:raise ValueError('No registered 3446-field Panache edition')
    return CountdownGym(module,parent,options)

SilentA20=make
