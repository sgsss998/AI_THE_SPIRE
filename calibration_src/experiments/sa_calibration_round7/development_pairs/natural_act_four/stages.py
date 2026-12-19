"""Search separately preserved turn frontiers, then submit and independently replay the accepted player actions."""
import sys
from functools import lru_cache,partial
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import arena
from .collector_purse import edition
from ...deep_state.historical_routes.current.build_paths.late_branches import search,second,panache_search

def run(file,label,kind,cut,width,keep,styles,salt,*first):
    support=panache_search if kind=='awakened' else second
    score=panache_search.scoring if kind=='awakened' else second.metrics
    plan=partial(bind(search.plan,metrics=score),victory_budget=5)
    play=bind(search.run,HERE_OUT=arena.HERE,candidate=edition,compiler=lru_cache(None)(support.compiler),plan=plan)
    return play(file,label,cut,first,width,keep,styles,salt)
if __name__=='__main__':run(*sys.argv[1:4],*map(int,sys.argv[4:]))
