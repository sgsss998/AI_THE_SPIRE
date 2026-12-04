"""Historical 704 fixed seeds with their original caps, permitting real seven-position IDs on a wider signed contract."""
from argparse import ArgumentParser
from dataclasses import replace
from functools import lru_cache
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from experiments.episode_outcomes193 import rollout
from .. import regression as old
from . import episode,geometry
from importlib import import_module
@lru_cache(maxsize=16)
def widths(module):return module.interface_signature()
class EndpointView(old.EndpointView):
    def __init__(self,module,engine,width):
        super().__init__(module,engine,width)
        self.signature=widths(module)
    def observe(self,f):
        sig=self.signature
        if self.width!=sig.observation_dimension or len(f.state.vector)!=self.width or len(f.supported_actions)!=sig.actions or f.action_version!=sig.action_version or f.state.state_version!=sig.state_version:
            raise ValueError('Observation or action set differs from its signed edition')
        self.frame=f
        return replace(f,state=replace(f.state,vector=f.state.vector[:3118]))
run_episode=bind(rollout.run_episode,endpoint=episode.endpoint,choose=episode.choose)
play=bind(old.replay,run_episode=run_episode,EndpointView=EndpointView)
def replay(task):
    with geometry.using(geometry.signature(import_module(task[0]))):return play(task)
run=bind(old.run,replay=replay)
if __name__=='__main__':
    c=ArgumentParser(description=__doc__);c.add_argument('--edition',required=True);c.add_argument('--workers',type=int,choices=range(1,17),default=4)
    a=c.parse_args();run(a.edition,a.workers)
