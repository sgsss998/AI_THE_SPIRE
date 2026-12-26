from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from .session import attach

TAG = '+angry-corpse-physical-two-discards-v1'

def wrap(parent):
    class Public(Projected):
        def project(self, frame):
            return replace(frame, state=replace(frame.state, state_version=frame.state.state_version+TAG))

    def make_session(engine=None):
        eng = parent.make_engine() if engine is None else engine
        return Public(attach(parent.make_session(eng)), eng)

    @lru_cache
    def signature():
        return version(parent.interface_signature(), make_session, TAG,
                       ('development_pairs/angry_discard/session.py','development_pairs/angry_discard/candidate.py',
                        'bonfire_colorless/mixed_hand/selection.py'))
    return SimpleNamespace(__name__=parent.__name__+'.angry_discard', make_engine=parent.make_engine,
                           make_session=make_session, interface_signature=signature, checks=parent.checks)
