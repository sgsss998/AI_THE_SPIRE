"""Hash all policy-facing changes on top of the verified S3118/A193 transition snapshot."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import sys
import json
from experiments.compact_transitions193.signature import signature as previous
from .session import make_session
HERE=Path(__file__).resolve().parent
FILES=['remaining_neow193/session.py','shining_light193/session.py','ordinary_events193/session.py',
       'ordinary_events193/combined.py','ordinary_reward_inventory193/session.py']
def component_hashes():
    return {k:sha256((HERE.parent/k).read_bytes()).hexdigest() for k in FILES}
def signature():
    base=previous()
    base.assert_matches(json.loads((HERE.parent/'compact_transitions193/INTERFACE.json').read_bytes()))
    parts=component_hashes()
    f=make_session().reset(35)
    base.assert_model_dimensions(len(f.state.vector),len(f.supported_actions))
    def combined(h):
        return sha256(json.dumps(dict(previous=h,components=parts),sort_keys=True).encode()).hexdigest()
    return replace(base,state_version=f.state.state_version,action_adapter_version=base.action_adapter_version+'+ordinary-events-rewards-v1',
                   action_source_sha256=combined(base.action_source_sha256),state_decoder_sha256=combined(base.state_decoder_sha256))
if __name__=='__main__':
    sig=signature();f=HERE/'INTERFACE.json'
    if '--write' in sys.argv:f.write_text(json.dumps(sig.metadata(),indent=2)+'\n')
    sig.assert_matches(json.loads(f.read_bytes()))
    print(sig.observation_dimension,sig.actions)
