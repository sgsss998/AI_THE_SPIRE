"""Version and validate the two delayed effects of Snecko Oil while keeping the parent ABI."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace

from ...opening_inventory import version
from . import session

TAG = '+snecko-oil-cost-and-queued-draw-v1'
SOURCES = ('ordinary_pairs/snecko/candidate.py', 'ordinary_pairs/snecko/session.py',
           'ordinary_pairs/snecko/oil.cpp', 'ordinary_pairs/brew/session.py',
           'selection_inventory/belt.py', 'shop_range/audit.py',
           'death_family/thief_rewards/observation/build.py')
CODES = (session.DRAW, session.COST, session.DOUBLE)


def strip(frame):
    values = list(frame.state.vector)
    for index in range(session.START, session.START + 50):
        if values[index] in CODES:
            values[index] = 0
    return replace(frame, state=replace(frame.state, vector=tuple(values)))


def checks_for(parent):
    def audit_frame(frame):
        issues = parent.audit_frame(strip(frame))
        queue = frame.state.vector[session.START:session.START + 50]
        for index, value in enumerate(queue):
            if value in (session.DRAW, session.DOUBLE) and queue[index + 1:index + 2] != (session.COST,):
                issues.append(dict(kind='oil_cost_action_missing_after_draw', expected=session.COST, actual=index))
        return issues

    def audit_transition(before, action, after):
        issues = parent.audit_transition(strip(before), action, strip(after))
        v, w = before.state.vector, after.state.vector
        if (before.page not in ('DELEGATED', 'SETUP_HAND') or not 70 <= action < 75
                or v[17 + action - 70] != session.WIRE or v[905] != 2):
            return issues
        queue_before = v[session.START:session.START + 50]
        queue_after = w[session.START:session.START + 50]
        added = [y for x, y in zip(queue_before, queue_after) if x != y]
        expected = [session.DOUBLE if session.BARK in v[32:112:2] else session.DRAW, session.COST]
        if (added != expected or w[17 + action - 70] or before.page != after.page or w[905] != 2
                or v[26:29] != w[26:29] or v[1253:1313] != w[1253:1313] or v[898:903] != w[898:903]):
            issues.append(dict(kind='oil_draw_and_cost_order', expected=expected, actual=added))
        return issues

    return SimpleNamespace(audit_frame=audit_frame, audit_transition=audit_transition)


class Tagged(session.Session):
    def project(self, frame):
        frame = super().project(frame)
        self.public = replace(frame, state=replace(frame.state, state_version=frame.state.state_version + TAG))
        return self.public


def wrap(parent):
    def make_engine(**kwargs):
        return session.install(parent.make_engine(**kwargs))

    def make_session(engine=None):
        engine = make_engine() if engine is None else session.install(engine)
        return Tagged(parent.make_session(engine), engine)

    @lru_cache(maxsize=1)
    def signature():
        return version(parent.interface_signature(), make_session, TAG, SOURCES)

    return SimpleNamespace(__name__=parent.__name__ + '.physical_oil', __file__=__file__,
                           make_engine=make_engine, make_session=make_session, interface_signature=signature,
                           checks=checks_for(parent.checks))
