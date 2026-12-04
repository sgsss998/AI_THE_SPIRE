from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session
from ...opening_inventory import version
from . import session

TAG = '+blocked-chest-and-elite-offer-modifiers-v1'
SOURCES = ('development_pairs/ectoplasm_elite_claims/session.py','development_pairs/ectoplasm_elite_claims/candidate.py',
           'development_pairs/elite_modifiers/session.py','development_pairs/discovery_mechanics/elite_bowl.py',
           'elite_claims/pickups.py','linked_loot/chests.py')

def wrap(parent):
    def make_engine(**kwargs):
        return session.install(parent.make_engine(**kwargs))
    class Public(Session):
        def project(self, f):
            f = session.project(f, self.engine)
            return replace(f, state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e = make_engine() if engine is None else session.install(engine)
        return Public(parent.make_session(e),e)
    def strip(f):
        require = f.state.state_version.count(TAG) == 1
        if not require:
            raise ValueError('Unexpected version on elite/chest reward frame')
        return replace(f,state=replace(f.state,state_version=f.state.state_version.replace(TAG,'')))
    checks = SimpleNamespace(audit_frame=lambda f: parent.checks.audit_frame(strip(f)),
                             audit_transition=lambda b,a,f: parent.checks.audit_transition(strip(b),a,strip(f)))
    @lru_cache
    def interface_signature():
        return version(parent.interface_signature(), make_session, TAG, SOURCES)
    return SimpleNamespace(__name__=parent.__name__+'.chest_and_elite_claims',__file__=__file__,
                           make_engine=make_engine,make_session=make_session,interface_signature=interface_signature,checks=checks)
