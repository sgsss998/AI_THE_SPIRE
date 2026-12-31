from dataclasses import replace
from .. import belt_candidate as first
from . import session
base=first.parent
TAG=first.TAG+'+ordinary-power-potions-v1'
def make_engine():return session.install(base.make_engine())

class Reviewed(first.Reviewed):
    def _publish(self,f):
        self.parent_frame=f
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG,vector=f.state.vector+session.queue(f,self.engine)))

def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Reviewed(session.attach(base.make_session(engine),engine),engine)

def interface_signature():
    from hashlib import sha256
    import json
    old=first.interface_signature()
    files={k:sha256((session.HERE/k).read_bytes()).hexdigest() for k in
           ('effects.cpp','session.py','candidate.py','audit.py','schema.json','../audit_costs.py')}
    def derive(prior):return sha256(json.dumps([prior,files],sort_keys=True).encode()).hexdigest()
    sig=replace(old,state_version=base.interface_signature().state_version+TAG,state_sha256=derive(old.state_sha256),
                state_decoder_sha256=derive(old.state_decoder_sha256),action_source_sha256=derive(old.action_source_sha256))
    f=make_session().reset(1);sig.assert_model_dimensions(len(f.state.vector),len(f.supported_actions))
    assert sig.state_version==f.state.state_version
    return sig
