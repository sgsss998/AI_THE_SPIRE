from importlib import import_module
import gymnasium as gym
import numpy as np
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state.gym_env import InstanceGym
from .geometry import parent_of

class SilentA20(InstanceGym):
    def __init__(self,edition,*,process_master,excluded_seeds=()):
        module=import_module(edition) if isinstance(edition,str) else edition
        parent=parent_of(module)
        super().__init__(parent,process_master=process_master,excluded_seeds=excluded_seeds)
        self.module=module
        self.signature=module.interface_signature()
        self.observation_space=gym.spaces.Box(-np.inf,np.inf,shape=(self.signature.observation_dimension,),dtype=np.float32)

make=SilentA20
