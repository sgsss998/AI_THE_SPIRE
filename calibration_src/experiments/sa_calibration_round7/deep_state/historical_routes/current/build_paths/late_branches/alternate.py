"""Use one development worker for the two late campfire decisions and the pending-copy control."""
from argparse import ArgumentParser
from functools import lru_cache,partial
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import collision,panache_search,preboss,search
from .port import HERE_OUT

def run(targets):
    if not (HERE_OUT/'PENDING_PAIR.json').exists():
        collision.run()
    scoring=partial(_local_dependencies(search.plan,metrics=panache_search.scoring),victory_budget=40)
    play=_local_dependencies(search.run,compiler=lru_cache(maxsize=1)(panache_search.compiler),plan=scoring)
    for offset,target in enumerate(targets):
        prefix=target.lower()+'-opening'
        proposal=target.lower()+'-boss'
        if not (HERE_OUT/(prefix+'.json')).exists():
            preboss.run(target,prefix)
        if not (HERE_OUT/(proposal+'.json')).exists():
            play(prefix+'.json',proposal,None,[],200,22,3,41+19*offset)

if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('targets',nargs='*',default=['WRAITH_FORM','WELL_LAID_PLANS','REST'])
    cli=parser.parse_args();run(cli.targets)
