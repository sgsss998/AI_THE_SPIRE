"""Build the read-only current-decision observer against the pinned game ABI."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from experiments.policy_backend_hand_order.candidate import PINNED_BUILD, PINNED_SHA, ROOT

HERE = Path(__file__).resolve().parent
NAME = "_sa_r2_tea_pending"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def build():
    parent = json.loads(PINNED_BUILD.read_bytes())
    assert digest(PINNED_BUILD) == PINNED_SHA and all(digest(ROOT / k) == v for k, v in parent["sources"].items())
    template = parent["modules"]["_fixture_setup"]
    source = HERE / "pending.cpp"
    output = HERE / "build"
    output.mkdir(exist_ok=True)
    binary = output / template["file"].replace("_fixture_setup", NAME)
    args = list(template["args"])
    args[args.index(str(PINNED_BUILD.parent / "sources/_fixture_setup.cpp"))] = str(source)
    args[-1] = str(binary)
    subprocess.run(args, check=True)
    sources = (source, Path(__file__), PINNED_BUILD)
    record = dict(name=NAME, parent_sha256=PINNED_SHA, file=binary.name, sha256=digest(binary),
                  sources={p.relative_to(ROOT).as_posix(): digest(p) for p in sources})
    path = output / "BUILD.json"
    path.write_text(json.dumps(record, indent=2) + "\n")
    print(digest(path))


if __name__ == "__main__":
    build()
