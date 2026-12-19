"""Add the public action and validate the two queued effects against the parent interface."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...opening_inventory import version
from ..discovery_boss_healing import core_entry as parent
from . import session

TAG = '+forge-at-discard-with-ornithopter-v1'
SOURCE_FILES = tuple('development_pairs/forge_with_ornithopter/' + name
                     for name in ('core_entry.py', 'session.py', 'queue.cpp'))

def problem():
    return dict(kind='forge_ornithopter_queue', expected='a Forge upgrade immediately followed by its 5 HP heal')

def has_toy(v):
    return any(session.REL.get(w) == 'TOY_ORNITHOPTER' for w in v[32:112:2] if w)

def normalized(f):
    vector = list(f.state.vector)
    indices = [i for i in range(session.START,session.START+50) if vector[i] == session.HEAL]
    errors = []
    if indices:
        index = indices[0]
        if (len(indices) != 1 or index == session.START or vector[index-1] != session.UPGRADE
                or f.page != 'DELEGATED' or f.done or not vector[7] or not has_toy(vector)):
            errors.append(problem())
        for i in indices:
            vector[i] = 0
    name = f.state.state_version
    if name.count(TAG) != 1:
        raise ValueError('Unregistered Forge/Ornithopter version')
    state = replace(f.state,vector=tuple(vector),state_version=name.replace(TAG,''))
    return replace(f,state=state), errors

def wrap(base):
    class Public(session.Public):
        def project(self,f):
            f = super().project(f)
            self.public = replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
            return self.public

    def make_session(engine=None):
        engine = base.make_engine() if engine is None else engine
        return Public(base.make_session(engine),engine)

    def frame(f):
        old, own = normalized(f)
        return [*base.checks.audit_frame(old), *own]

    def transition(b,a,f):
        source, old_errors = normalized(b)
        dest, new_errors = normalized(f)
        issues = [*base.checks.audit_transition(source,a,dest), *old_errors, *new_errors]
        v = b.state.vector
        if (70 <= a < 75 and b.page == 'DELEGATED' and v[17+a-70] == session.WIRE and
                has_toy(v) and any(b.supported_actions[110:120]) and v[6] == 9 and v[26]):
            before = v[session.START:session.START+50]
            after = f.state.vector[session.START:session.START+50]
            if [y for x,y in zip(before,after) if x!=y] != [session.UPGRADE, session.HEAL]:
                issues.append(problem())
        return issues

    @lru_cache
    def signature():
        return version(base.interface_signature(),make_session,TAG,SOURCE_FILES)

    return SimpleNamespace(make_engine=base.make_engine,make_session=make_session,interface_signature=signature,
                           checks=SimpleNamespace(audit_frame=frame,audit_transition=transition))

core = wrap(parent)
make_engine = core.make_engine
make_session = core.make_session
interface_signature = core.interface_signature
checks = core.checks
