"""Use the signed 3652 observation through the same Gym reset, action and reward paths."""
from importlib import import_module
import gymnasium as gym
import numpy as np
from experiments.sa_calibration_round7.acceptance_wide.gym_env import SilentA20 as Existing
from . import edition

class InstanceGym(Existing):
    def __init__(self,module,*,process_master,excluded_seeds=()):
        gym.Env.__init__(self)
        if not isinstance(process_master,str) or not process_master:
            raise ValueError('A reproducible independent process master is required')
        self.module=import_module(module) if isinstance(module,str) else module
        self.signature=self.module.interface_signature()
        parent=self.module.card_parent
        if self.signature!=edition.wrap(parent,parent.interface_signature()).interface_signature():
            raise ValueError('Unregistered card-instance source or parent hash')
        self.process_master=process_master
        self.excluded=frozenset(excluded_seeds)
        self.observation_space=gym.spaces.Box(-np.inf,np.inf,shape=(edition.WIDTH,),dtype=np.float32)
        self.action_space=gym.spaces.Discrete(224)
        self.frame=self.session=self.episode_seed=None
    def read(self,frame):
        if frame.action_gaps or frame.policy_mask is None:raise ValueError('Incomplete public action menu')
        if self.module.checks.audit_frame(frame):raise ValueError('Incorrect card-instance observation')
        if (len(frame.policy_mask)!=224 or bool(any(frame.policy_mask))==bool(frame.done)
                or frame.policy_mask!=self.session.real_action_mask(frame_id=frame.frame_id)):
            raise ValueError('Published and executable actions disagree')
        obs=np.asarray(frame.state.vector,dtype=np.float32)
        if (not self.observation_space.contains(obs) or
                not np.array_equal(obs.astype(np.float64),np.asarray(frame.state.vector,dtype=np.float64))):
            raise ValueError('Invalid observation shape or precision')
        self.frame=frame
        return obs
