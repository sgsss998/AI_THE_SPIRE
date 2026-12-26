"""Relink one patched translation unit with the frozen stable-HAND ABI in a fresh directory."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from uuid import uuid4

from experiments.policy_backend_hand_order.candidate import PINNED_BUILD, PINNED_SHA, ROOT

HERE = Path(__file__).resolve().parent
VENDOR = ROOT / 'vendor/sts_lightspeed'
ORIGINAL = VENDOR / 'src/game/GameContext.cpp'
ORIGINAL_SHA = '58239c60631a1d93a7b268aa1f24949f171851be4c383148b7bffcbc1678fb67'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build():
    assert digest(PINNED_BUILD) == PINNED_SHA and digest(ORIGINAL) == ORIGINAL_SHA
    parent = json.loads(PINNED_BUILD.read_bytes())
    for name, expected in parent['sources'].items():
        assert digest(ROOT/name) == expected, name
    dest = HERE/'build'/str(uuid4())
    dest.mkdir(parents=True)
    source = dest/'GameContext.cpp'
    shutil.copyfile(ORIGINAL,source)
    hp_patch = ROOT/'experiments/neow_rules_patch/neow_hp.patch'
    assert digest(hp_patch)=="b57575c332e121c1d922c4450b9b9baccc160b59f37c6a615781ac230a266506"
    subprocess.run(['/usr/bin/patch','-p0','-i',str(hp_patch)],cwd=dest,check=True)
    patch = HERE/'transform.patch' 
    subprocess.run(['/usr/bin/patch','-p0','-i',str(patch)],cwd=dest,check=True)
    old = parent['modules']['_fixture_setup']
    args = list(old['args'])
    origlib = Path(args[-3])
    local = dest/'libsts_core.a'
    includes = [i for i in args if i.startswith('-I')]
    member = 'GameContext.cpp.o'
    subprocess.run(['/usr/bin/c++','-std=c++17','-O3','-DNDEBUG','-fPIC','-Wno-shift-count-overflow',
                    *includes,'-c',str(source),'-o',member],cwd=dest,check=True)
    shutil.copyfile(origlib,local)
    subprocess.run(['/usr/bin/ar','-r',str(local),member],cwd=dest,check=True)
    def members(lib):
        return subprocess.check_output(['/usr/bin/ar','-t',str(lib)],text=True).splitlines()
    original_members = members(origlib)
    assert original_members == members(local) and original_members.count(member) == 1
    diffs = []
    for name in original_members:
        if name.startswith('__.'):
            continue
        before,after = [subprocess.check_output(['/usr/bin/ar','-p',str(lib),name]) for lib in (origlib,local)]
        if before!=after:
            diffs.append(name)
    assert diffs == [member]
    target = dest/old['file'].replace('_fixture_setup','_neow_transform_two')
    args[-4:] = [str(HERE/'module.cpp'),str(local),'-o',str(target)]
    subprocess.run(args,cwd=dest,check=True)
    inputs = [PINNED_BUILD,Path(__file__),ORIGINAL,hp_patch,patch,source,origlib,local,HERE/'module.cpp']
    receipt = dict(name='_neow_transform_two',file=target.name,sha256=digest(target),parent_sha256=PINNED_SHA,
                   changed_members=diffs,sources={str(p.relative_to(ROOT)):digest(p) for p in inputs},
                   training_eligible=False)
    manifest=dest/'BUILD.json'
    manifest.write_text(json.dumps(receipt,indent=2)+'\n')
    print(manifest.relative_to(HERE),digest(manifest))


if __name__=='__main__':
    build()
