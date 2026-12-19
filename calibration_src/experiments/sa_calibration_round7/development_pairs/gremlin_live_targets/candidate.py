from functools import lru_cache
from types import SimpleNamespace
from ...opening_inventory import version
from . import session,coordinates
SOURCES=tuple('development_pairs/gremlin_live_targets/'+n for n in ('session.py','coordinates.py','candidate.py'))
def wrap(parent):
    def make_session(engine=None):
        e=parent.make_engine() if engine is None else engine
        return session.Session(parent.make_session(e),e)
    @lru_cache
    def sig():
        baseline=parent.interface_signature()
        if (baseline.observation_dimension,baseline.actions)!=(3430,224):raise ValueError('Expected the seven-body core before independent random words')
        return version(baseline,make_session,session.TAG,SOURCES)
    return SimpleNamespace(__name__=parent.__name__+'.occupied_gremlins',__file__=__file__,make_engine=parent.make_engine,
                           make_session=make_session,interface_signature=sig,checks=parent.checks,retail_action=coordinates.retail_action,retail_command=coordinates.retail_command)
