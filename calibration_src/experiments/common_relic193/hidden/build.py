"""Build an isolated, test-only relic-pool swap probe against the checked simulator ABI."""
from pathlib import Path
from hashlib import sha256
import json
import subprocess
from uuid import uuid4
from experiments.policy_backend_hand_order.candidate import PINNED_BUILD,PINNED_SHA,ROOT
HERE=Path(__file__).resolve().parent
def digest(p):
    return sha256(p.read_bytes()).hexdigest()
def build():
    if digest(PINNED_BUILD)!=PINNED_SHA: raise ValueError('Unreviewed ABI')
    parent=json.loads(PINNED_BUILD.read_bytes())
    for f,h in parent['sources'].items():
        if digest(ROOT/f)!=h:raise ValueError(f)
    dest=HERE/'build'/str(uuid4());dest.mkdir(parents=True)
    old=parent['modules']['_fixture_setup']
    target=dest/old['file'].replace('_fixture_setup','_hidden_neow_common_test')
    source=HERE/'probe.cpp'
    args=list(old['args'])
    args[args.index(str(PINNED_BUILD.parent/'sources/_fixture_setup.cpp'))]=str(source)
    args[-1]=str(target)
    subprocess.run(args,check=True)
    receipt=dict(parent_sha256=PINNED_SHA,name='_hidden_neow_common_test',file=target.name,sha256=digest(target),
                 sources={str(f.relative_to(ROOT)):digest(f) for f in (source,Path(__file__),PINNED_BUILD)},
                 compiler_args=args,training_eligible=False)
    path=dest/'BUILD.json';path.write_text(json.dumps(receipt,indent=2)+'\n')
    print(path.relative_to(HERE),digest(path))
if __name__=='__main__':build()
