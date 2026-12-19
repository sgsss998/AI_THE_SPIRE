"""Keep the candidate contract distinct from old checkpoints even when the widths agree."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import argparse
from experiments.compact_frontier193.signatures import signature as previous_signature
from experiments.ordinary_death193.session import BUILD as DEATH_BUILD,PIN as DEATH_PIN
from experiments.neow_transform_two193.kernel import MANIFEST as TRANSFORM_BUILD,PIN as TRANSFORM_PIN
from . import make_session

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SOURCES=("experiments/compact_decisions193/__init__.py","experiments/paired_compact193/map_count.py",
         "experiments/paired_compact193/entry_counters.py","experiments/neow_maxhp193/session.py",
         "experiments/ordinary_death193/session.py","experiments/ordinary_death193/queue.cpp",
         "experiments/neow_transform_two193/session.py","experiments/neow_transform_two193/kernel.py",
         "experiments/neow_transform_two193/module.cpp","experiments/neow_transform_two193/transform.patch")

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def signature():
    base=previous_signature(True)
    base.assert_matches(json.loads((ROOT/"experiments/compact_frontier193/SETTLED_INTERFACE.json").read_bytes()))
    sources={f:digest(ROOT/f) for f in SOURCES}
    for path,pin in ((DEATH_BUILD,DEATH_PIN),(TRANSFORM_BUILD,TRANSFORM_PIN)):
        if digest(path)!=pin:
            raise ValueError("Changed kernel observer or transform build")
        sources[str(path.relative_to(ROOT))]=pin
    frame=make_session().reset(1)
    base.assert_model_dimensions(len(frame.state.vector),len(frame.supported_actions))
    def combined(parent):
        return sha256(json.dumps(dict(parent=parent,sources=sources),sort_keys=True).encode()).hexdigest()
    return replace(base,state_version=frame.state.state_version,
                   action_adapter_version=base.action_adapter_version+"+compact-decisions-v2",
                   state_decoder_sha256=combined(base.state_decoder_sha256),action_source_sha256=combined(base.action_source_sha256))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--write",action="store_true")
    args=p.parse_args()
    sig=signature()
    dest=HERE/"INTERFACE.json"
    if args.write:
        dest.write_text(json.dumps(sig.metadata(),indent=2)+"\n")
    sig.assert_matches(json.loads(dest.read_bytes()))
    print(sig.observation_dimension,sig.actions,sig.state_version)

