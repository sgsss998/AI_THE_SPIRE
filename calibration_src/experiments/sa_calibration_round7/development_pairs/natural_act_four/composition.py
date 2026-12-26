"""Apply both validated mechanisms to a complete S3652/A224 parent without shifting coordinates."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session
from ...opening_inventory import version
from . import cultist_blast
from .collector_purse import session as purse

TAG='+natural-fourth-act-passive-purse-and-resolved-blast-v1'
FILES=tuple('development_pairs/natural_act_four/'+f for f in ('composition.py','cultist_blast.py','collector_purse/session.py'))

def wrap(parent):
    base=parent.interface_signature()
    if (base.observation_dimension,base.actions)!=(3652,224):
        raise ValueError('Expected the complete 3652-state/224-action parent')
    def make_engine(**kwargs):
        return purse.install(parent.make_engine(**kwargs))
    class Public(Session):
        def project(self,f):
            out=purse.project(f,self.engine)
            return replace(out,state=replace(out.state,state_version=out.state.state_version+TAG))
    def make_session(engine=None):
        e=make_engine() if engine is None else purse.install(engine)
        return Public(cultist_blast.install(parent.make_session(e)),e)
    def strip(f):
        label=f.state.state_version
        if not label.endswith(TAG):raise ValueError('Unexpected derived version')
        return replace(f,state=replace(f.state,state_version=label.removesuffix(TAG)))
    def frame(f):return parent.checks.audit_frame(strip(f))
    def transition(b,a,f):return parent.checks.audit_transition(strip(b),a,strip(f))
    @lru_cache
    def signature():return version(base,make_session,TAG,FILES)
    return SimpleNamespace(make_engine=make_engine,make_session=make_session,interface_signature=signature,
            checks=SimpleNamespace(audit_frame=frame,audit_transition=transition),__file__=__file__,__name__=parent.__name__+'.natural_fourth_act')
