from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session
from ...opening_inventory import version
from ..floor_ten_shop import core_entry as parent
from . import astro_session as session,kernel

TAG='+original-astrolabe-curse-pool-v1'
FILES=tuple('development_pairs/registered_permanent_grids/'+n for n in ('core_entry.py','astro_session.py','kernel.py','astro_kernel.cpp'))


def wrap(base):
    def make_engine(**kwargs):return session.attach(base.make_engine(**kwargs))
    class Public(Session):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=make_engine() if engine is None else session.attach(engine)
        return Public(base.make_session(e),e)
    def strip(f):
        name=f.state.state_version
        if name.count(TAG)!=1:raise ValueError('Unexpected Astrolabe version')
        return replace(f,state=replace(f.state,state_version=name.replace(TAG,'')))
    @lru_cache
    def signature():
        from hashlib import sha256
        s=version(base.interface_signature(),make_session,TAG,FILES)
        native=sha256(kernel.source_text().encode()).hexdigest()
        def link(v):return sha256((v+native).encode()).hexdigest()
        return replace(s,state_sha256=link(s.state_sha256),state_decoder_sha256=link(s.state_decoder_sha256))
    def frame(f):return base.checks.audit_frame(strip(f))
    def transition(b,a,f):return base.checks.audit_transition(strip(b),a,strip(f))
    return SimpleNamespace(__name__=__name__,__file__=__file__,make_engine=make_engine,make_session=make_session,interface_signature=signature,
                           checks=SimpleNamespace(audit_frame=frame,audit_transition=transition))
core=wrap(parent)
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
