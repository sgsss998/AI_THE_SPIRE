"""Development build with physical potion operations and their pending battle effects."""
from dataclasses import replace
from .. import city_inventory as parent
from . import belt
from .session import project
TAG='+r7-hand-potion-queue-v1'

def make_engine():return belt.install(parent.make_engine())

class Reviewed:
    def __init__(self,delegate,engine):
        self.delegate=delegate;self.engine=engine
    def __getattr__(self,name):return getattr(self.delegate,name)
    def _publish(self,f):
        f=project(f,self.engine)
        self.parent_frame=f
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG,
                                       vector=f.state.vector+belt.queue(f,self.engine)))
    def reset(self,*args,**kwargs):return self._publish(self.delegate.reset(*args,**kwargs))
    def reset_fixture(self,*args,**kwargs):return self._publish(self.delegate.reset_fixture(*args,**kwargs))
    def step(self,*args,**kwargs):return self._publish(self.delegate.step(*args,**kwargs))

def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Reviewed(belt.attach(parent.make_session(engine),engine),engine)


def interface_signature():
    from hashlib import sha256
    import json
    paths=('belt_candidate.py','session.py','belt.py','belt.cpp','schema.json','audit.py')
    hashes={path:sha256((belt.HERE/path).read_bytes()).hexdigest() for path in paths}
    old=parent.interface_signature()
    def derived(original):return sha256(json.dumps([original,hashes],sort_keys=True).encode()).hexdigest()
    sig=replace(old,observation_dimension=old.observation_dimension+belt.WIDTH,state_version=old.state_version+TAG,
                state_sha256=derived(old.state_sha256),state_decoder_sha256=derived(old.state_decoder_sha256),
                action_source_sha256=derived(old.action_source_sha256))
    f=make_session().reset(1)
    sig.assert_model_dimensions(len(f.state.vector),len(f.supported_actions))
    assert f.state.state_version==sig.state_version
    return sig
