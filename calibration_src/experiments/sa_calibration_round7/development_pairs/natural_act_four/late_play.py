"""Explore a late-boss prefix using scratch states and replay every chosen action from Neow."""
import sys
from functools import lru_cache,partial
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import arena,cultist_blast,resource_search,stages
from ...deep_state.historical_routes.current.build_paths.late_branches import search,second,panache_search

def run(src,tag,style,cut,width,keep,styles,salt,*opening):
    if style=='conserve':
        compile_search,rank=resource_search.compiler,resource_search.metrics
    elif style=='awakened':
        compile_search,rank=panache_search.compiler,panache_search.scoring
    elif style=='twins':
        compile_search,rank=second.compiler,second.metrics
    else:raise ValueError(style)
    plan=partial(bind(search.plan,metrics=rank),victory_budget=6)
    return bind(search.run,HERE_OUT=arena.HERE,candidate=cultist_blast,compiler=lru_cache(None)(compile_search),plan=plan)(src,tag,cut,opening,width,keep,styles,salt)
if __name__=='__main__':run(*sys.argv[1:4],*map(int,sys.argv[4:]))
