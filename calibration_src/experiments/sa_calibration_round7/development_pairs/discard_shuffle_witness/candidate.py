from functools import lru_cache
from dataclasses import replace
from types import SimpleNamespace
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from . import session

TAG = '+ordinary-dead-discard-shuffle-witness-v2'
SOURCES = ('development_pairs/death_survey/chaos.py','development_pairs/death_survey/discard.py',
           'development_pairs/discard_shuffle_witness/session.py','development_pairs/discard_shuffle_witness/candidate.py')

def wrap(parent):
    class Public(Projected):
        def project(self, frame):
            return replace(frame, state=replace(frame.state,state_version=frame.state.state_version + TAG))

    def make_session(engine=None):
        e = parent.make_engine() if engine is None else engine
        return Public(session.attach(parent.make_session(e),getattr(e,'_observed_discard_shuffle',None)),e)

    @lru_cache
    def signature():
        return version(parent.interface_signature(), make_session, TAG, SOURCES)

    return SimpleNamespace(__name__=parent.__name__+'.ordinary_discard_v2',make_engine=parent.make_engine,
                           make_session=make_session,interface_signature=signature,checks=parent.checks)
