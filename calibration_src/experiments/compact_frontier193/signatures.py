"""Pin the two A193 observation protocols independently of the immutable previous interfaces."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

from experiments.runtime_death_boundary.session import BUILD as DEATH_BUILD, PIN as DEATH_HASH
from silent_env.interface import InterfaceSignature, InterfaceMismatch
from . import make_session

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
COMMON = ("experiments/action193_grid/session.py", "experiments/compact_frontier193/session.py",
          "experiments/compact_frontier193/__init__.py", "experiments/neow_talk_mask193/session.py",
          "experiments/reward_frontier193/session.py", "experiments/neow_direct_frontier193/session.py")


def digest(sources):
    return sha256(json.dumps(sources, sort_keys=True).encode()).hexdigest()


def signature(strict):
    base = InterfaceSignature.for_policy_193()
    base.assert_matches(json.loads((ROOT/"contracts/policy_interface_signature_193.json").read_bytes()))
    frame = make_session(require_settlement=strict).reset(1)
    base.assert_model_dimensions(len(frame.state.vector), len(frame.supported_actions))
    files = COMMON
    if strict:
        if sha256(DEATH_BUILD.read_bytes()).hexdigest() != DEATH_HASH:
            raise InterfaceMismatch("Unreviewed combat phase probe")
        files += ("experiments/runtime_death_boundary/session.py","experiments/runtime_death_boundary/queue.cpp")
    src = {name:sha256((ROOT/name).read_bytes()).hexdigest() for name in files}
    if strict:
        src["death_build"] = DEATH_HASH
    return replace(base, state_version=frame.state.state_version,
                   action_adapter_version=base.action_adapter_version + ("+frontier-settled" if strict else "+frontier-opening"),
                   state_decoder_sha256=digest({**src,"base_decoder":base.state_decoder_sha256}),
                   action_source_sha256=digest({**src,"base_actions":base.action_source_sha256}))


def main(write):
    for strict, name in ((False,"OPENINGS_INTERFACE.json"),(True,"SETTLED_INTERFACE.json")):
        sig = signature(strict)
        spec = HERE / name
        if write:
            spec.write_text(json.dumps(sig.metadata(), indent=2)+"\n")
        sig.assert_matches(json.loads(spec.read_bytes()))
        print(name, sig.observation_dimension, sig.actions, sig.state_version)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--write", action="store_true")
    main(cli.parse_args().write)
