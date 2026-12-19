"""Spend one combat worker on a named ordinary prefix, then replay only publicly legal inputs."""
import argparse
from functools import lru_cache,partial
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .source import HERE,EXISTING,campaign,edition,search,second,panache_search
def run(src,out,boss,width,keep,styles,salt,cut,win_budget,first=()):
    from ...deep_state.historical_routes.current.build_paths import segments
    support={'twins':second,'awakened':panache_search,'known':segments}[boss]
    def read(path):
        return campaign.read(path if path.exists() else EXISTING/path.name)
    score=support.scoring if boss=='awakened' else support.metrics
    planner=partial(_local_dependencies(search.plan,metrics=score),victory_budget=win_budget)
    execute=_local_dependencies(search.run,compiler=lru_cache(maxsize=1)(support.compiler),plan=planner,
                                 HERE_OUT=HERE,candidate=edition,read=read)
    return execute(src,out,cut,first,width,keep,styles,salt)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('src');p.add_argument('out');p.add_argument('boss',choices=['twins','awakened','known'])
    p.add_argument('--width',type=int,default=180);p.add_argument('--keep',type=int,default=18)
    p.add_argument('--styles',type=int,default=4);p.add_argument('--salt',type=int,default=63)
    p.add_argument('--first',type=int,nargs='*',default=[])
    p.add_argument('--win-budget',type=int,default=30);p.add_argument('--cut',type=int)
    a=p.parse_args();run(a.src,a.out,a.boss,a.width,a.keep,a.styles,a.salt,a.cut,a.win_budget,a.first)
