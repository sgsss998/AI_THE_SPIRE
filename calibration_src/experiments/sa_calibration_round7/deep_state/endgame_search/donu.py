"""Search the reached pair of Act III bosses without editing the starting game or a floor state."""
from functools import lru_cache
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from argparse import ArgumentParser
from .tournament import HERE,build,read
from . import act_three
from ..bronze_setup.physical import replay_battle
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind

@lru_cache
def planner():
    baseline=(HERE/'battle.cpp').read_text()
    a=baseline.index('static double quality(');b=baseline.index('static std::vector<int> raw',a)
    code=baseline[:a]+(HERE/'donu_score.hpp').read_text()+baseline[b:]
    code=code.replace('"../natural/beam.hpp"','"'+str(HERE.parent/'natural/beam.hpp')+'"')
    code=code.replace('PYBIND11_MODULE(_r7_endgame_search','PYBIND11_MODULE(_r7_donu_search')
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'planner.cpp';path.write_text(code)
        return build(tmp,path,'_r7_donu_search')

if __name__=='__main__':
    p=ArgumentParser();p.add_argument('source');p.add_argument('width',type=int);p.add_argument('trials',type=int)
    args=p.parse_args();case=read(HERE/args.source);edition=import_module(case['edition'])
    bind(act_three.run,public_battle=replay_battle)(args.source,50,args.width,args.trials,ed=edition,planner=planner())
