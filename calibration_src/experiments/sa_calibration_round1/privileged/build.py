"""Compile a read-only observer with the exact policy-kernel ABI and record its inputs."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from experiments.policy_backend_hand_order.candidate import PINNED_BUILD, PINNED_SHA, ROOT

HERE=Path(__file__).resolve().parent
NAME="_sa_r1_privileged_top_v1"

def digest(p):return sha256(p.read_bytes()).hexdigest()

def build():
    parent=json.loads(PINNED_BUILD.read_bytes())
    if digest(PINNED_BUILD)!=PINNED_SHA or any(digest(ROOT/k)!=v for k,v in parent["sources"].items()):
        raise RuntimeError("Policy engine sources differ from the known ABI")
    output=HERE/"build"
    output.mkdir(exist_ok=True)
    source=HERE/"probe.cpp"
    template=parent["modules"]["_fixture_setup"]
    binary=output/template["file"].replace("_fixture_setup",NAME)
    args=list(template["args"])
    args[args.index(str(PINNED_BUILD.parent/"sources/_fixture_setup.cpp"))]=str(source)
    args[-1]=str(binary)
    subprocess.run(args,check=True)
    manifest=dict(name=NAME,parent_sha256=PINNED_SHA,file=binary.name,sha256=digest(binary),
                  sources={str(p.relative_to(ROOT)):digest(p) for p in (source,Path(__file__),PINNED_BUILD)})
    path=output/"BUILD.json"
    path.write_text(json.dumps(manifest,indent=2)+"\n")
    print(digest(path))
if __name__=="__main__":build()
