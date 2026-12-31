"""Provide the signed observation through the public Gym training API."""
import gymnasium as gym
import numpy as np
from ....deep_state.historical_routes.current.build_paths.late_branches.nightmare_state.gym_env import InstanceGym
from . import edition,geometry

class SilentA20(InstanceGym):
    def __init__(self,*,process_master,excluded_seeds=()):
        super().__init__(geometry.parent_of(edition),process_master=process_master,excluded_seeds=excluded_seeds)
        self.module=edition
        self.signature=edition.interface_signature()
        self.observation_space=gym.spaces.Box(-np.inf,np.inf,shape=(self.signature.observation_dimension,),dtype=np.float32)
