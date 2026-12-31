"""Compare the full state and action stream with the signed 838-frame Heart replay."""
from hashlib import sha256
from struct import Struct
from ..natural_act_four import arena
from ...deep_state.natural import run as route
from . import edition,campaign

def run():
    q=campaign.files.read(arena.HERE/'ACT4_FURTHEST.json')
    ref=arena.HERE/'registration/ENCOUNTERS.json'
    assert campaign.files.sha(ref)=='48ede86fed7e3eaa69acd680d211aeca0abeefef19815cd502f2b77a1f24dcfe'
    baseline=campaign.files.read(ref)['physical_frame_digests']
    assert len(set(baseline))==1
    e=edition.make_engine();s=edition.make_session(e);f=s.reset(q['seed'],ascension=20,final_act=True)
    h=sha256();pack=Struct('<3652f');checked=0
    for i,a in enumerate([*q['actions'],None]):
        assert len(f.supported_actions)==224
        h.update(pack.pack(*f.state.vector));h.update(bytes(f.supported_actions));h.update(bytes([int(f.done)]))
        assert not edition.checks.audit_frame(f),(i,'invalid frame')
        if a is not None:
            assert f.supported_actions[a],(i,'unavailable action')
            after=route.step(s,f,a)
            assert not edition.checks.audit_transition(f,a,after),(i,'invalid transition')
            f=after;checked+=1
    assert f.done and f.state.vector[0]==31 and checked==837 and h.hexdigest()==baseline[0]
    campaign.files.write(campaign.HERE/'HEART_VECTORS.json',dict(signature=edition.interface_signature().state_sha256,
        reference=campaign.files.sha(ref),frames=checked+1,actions=checked,S=3652,A=224,full_digest=h.hexdigest()))
if __name__=='__main__':run()
