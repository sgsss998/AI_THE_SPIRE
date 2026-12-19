"""Route known S3445/S3446 policies to their existing Gym and S3652 to the signed card-instance Gym."""
from importlib import import_module
from ....panache.wide import gym_env as prior
from ..gym_env import InstanceGym
def make(edition,*,process_master,excluded_seeds=()):
    module=import_module(edition)
    options=dict(process_master=process_master,excluded_seeds=excluded_seeds)
    if module.interface_signature().observation_dimension==3652:return InstanceGym(module,**options)
    return prior.make(edition,**options)
SilentA20=make
