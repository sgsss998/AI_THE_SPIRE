from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from ..roster_offers import edition as parent
from . import session

TAG = '+smith-fear-discard-v1'

def wrap(base):
    def make_engine(*, neow_curse_timing='settled'):
        return session.install(base.make_engine(neow_curse_timing=neow_curse_timing))
    class Session(Projected):
        def project(self, frame):
            return replace(frame, state=replace(frame.state, state_version=frame.state.state_version+TAG))
    def make_session(engine=None):
        engine = make_engine() if engine is None else engine
        return Session(base.make_session(engine), engine)
    @lru_cache
    def interface_signature():
        paths = ('deep_state/smith_fear/edition.py', 'deep_state/smith_fear/session.py')
        return version(base.interface_signature(), make_session, TAG, paths)
    return SimpleNamespace(make_engine=make_engine, make_session=make_session,
                           interface_signature=interface_signature, checks=base.checks)

runtime = wrap(parent)
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
