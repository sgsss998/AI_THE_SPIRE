from dataclasses import replace
from hashlib import sha256
from functools import lru_cache
from types import SimpleNamespace
from . import session,kernel
from ..residual_potions import candidate as old

def wrap(parent,checks=None):
    previous_signature=lru_cache(maxsize=1)(parent.interface_signature)
    def make_session(engine=None):
        e=parent.make_engine() if engine is None else engine
        return session.attach(parent.make_session(e),e)
    @lru_cache(maxsize=1)
    def interface_signature():
        f=previous_signature()
        if f.actions not in (193,223):raise ValueError('Expected a 193/223 parent')
        files=''.join(sha256((kernel.HERE/p).read_bytes()).hexdigest() for p in ('session.py','smoke.cpp','candidate.py','kernel.py','audit.py','native.py','schema.json','ORIGINAL_CLOCK.json','RetailEscapeClock.java'))
        digest=lambda value:sha256((value+files).encode()).hexdigest()
        return replace(f,actions=224,observation_dimension=f.observation_dimension+1,state_version=f.state_version+session.TAG,
            state_sha256=digest(f.state_sha256),state_decoder_sha256=digest(f.state_decoder_sha256),
            action_version=f.action_version+session.TAG,action_adapter_version=f.action_adapter_version+session.TAG,
            action_coordinates=f.action_coordinates+session.TAG,action_contract_sha256=digest(f.action_contract_sha256),action_source_sha256=digest(f.action_source_sha256))
    from .audit import for_parent
    return SimpleNamespace(__name__=parent.__name__+'.timed_escape',__file__=__file__,make_engine=parent.make_engine,
        make_session=make_session,interface_signature=interface_signature,checks=for_parent(checks or getattr(parent,'checks',None),previous_signature))
