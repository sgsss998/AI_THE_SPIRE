"""Pin the same public interface used by each differential and diagnostic rollout."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys
from experiments.compact_decisions193.signature import signature as previous,digest
from experiments.death_semantics193.session import BUILD,PIN
from . import make_session

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SOURCES=(
    'compact_transitions193/__init__.py','compact_transitions193/maps.py',
    'common_relic193/rules.py','common_relic193/session.py',
    'death_semantics193/__init__.py','death_semantics193/session.py','death_semantics193/queue.cpp',
    'grid_sources193/session.py','reward_sources193/session.py')

def signature():
    base=previous()
    base.assert_matches(json.loads((HERE.parent/'compact_decisions193/INTERFACE.json').read_bytes()))
    if digest(BUILD)!=PIN:
        raise ValueError('Unexpected death settlement build')
    parts={s:digest(HERE.parent/s) for s in SOURCES}
    parts[str(BUILD.relative_to(ROOT))]=PIN
    f=make_session().reset(35)
    base.assert_model_dimensions(len(f.state.vector),len(f.supported_actions))
    def combined(h):
        return sha256(json.dumps(dict(previous=h,components=parts),sort_keys=True).encode()).hexdigest()
    return replace(base,state_version=f.state.state_version,
                   action_adapter_version=base.action_adapter_version+'+public-transitions-v1',
                   state_decoder_sha256=combined(base.state_decoder_sha256),action_source_sha256=combined(base.action_source_sha256))

if __name__=='__main__':
    sig=signature()
    path=HERE/'INTERFACE.json'
    if '--write' in sys.argv:
        path.write_text(json.dumps(sig.metadata(),indent=2)+'\n')
    sig.assert_matches(json.loads(path.read_bytes()))
    print(sig.observation_dimension,sig.actions)
