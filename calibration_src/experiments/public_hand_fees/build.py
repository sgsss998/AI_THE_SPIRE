"""Compile a source-bound extension against the existing reviewed simulator."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from uuid import uuid4

from experiments.policy_backend_hand_order.candidate import PINNED_BUILD, PINNED_SHA, ROOT

HERE = Path(__file__).resolve().parent


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    if digest(PINNED_BUILD) != PINNED_SHA:
        raise ValueError("Changed gameplay ABI")
    receipt = json.loads(PINNED_BUILD.read_bytes())
    for rel, expected in receipt["sources"].items():
        if digest(ROOT/rel) != expected:
            raise ValueError("Changed pinned ABI input: "+rel)
    parent = receipt["modules"]["_fixture_setup"]
    outdir = HERE/"build"/str(uuid4())
    outdir.mkdir(parents=True)
    name = "_ordinary_hand_icons"
    output = outdir/parent["file"].replace("_fixture_setup", name)
    source = HERE/"probe.cpp"
    args = parent["args"].copy()
    args[args.index(str(PINNED_BUILD.parent/"sources/_fixture_setup.cpp"))] = str(source)
    args[-1] = str(output)
    subprocess.run(args,check=True)
    manifest = outdir/"BUILD.json"
    manifest.write_text(json.dumps(dict(parent_sha256=PINNED_SHA, name=name,file=output.name,
        sha256=digest(output),sources={str(f.relative_to(ROOT)):digest(f) for f in (source,HERE/"icon.h",Path(__file__))},
        compiler_args=args,training_eligible=False),indent=2)+"\n")
    print(manifest.relative_to(HERE),digest(manifest))


if __name__=="__main__":
    main()
