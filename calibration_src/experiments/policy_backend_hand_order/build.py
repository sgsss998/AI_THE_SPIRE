"""Link three pybind clients, with the exact ABI and archive verified by the native comparison."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import platform
import shlex
import shutil
import subprocess
import sys
import sysconfig
import uuid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STABLE = ROOT / 'experiments/hand_order_backend/stable_a146/build/70d5bb5f-8c71-4a32-9028-987c1cbb3877'
SOURCE = {
    STABLE/'BUILD.json':'72f37a119778b61415427da6000ac1ac4cb14d9f8553b47411718c9c00f3435c',
    ROOT/'cpp/public_probe.cpp':'729810f0210e4179b3db2bd699bab998c0b69a96b5a2540a0b85bf8285eda51e',
    ROOT/'vendor/sts_lightspeed/bindings/sts_env.cpp':'6eb12b84434fe1adde6864c3bdd1bf5d4203adc66550b40dd5450fa0e92cfee9',
    ROOT/'contracts/state_schema.json':'d7913ccff6e4ff92d382e4d552a30a134bfcf873d6866ef4b73c661b46af1fe9',
    ROOT/'src/silent_env/observation.py':'fab7d2f3e9b0b8b76d5333077c3b389527261e2c71810eb054c17f6c4c1271f6',
    ROOT/'src/silent_env/supplement_producer.py':'ce3a69e6e2bfeb7d83ea6484c6e6f1acc12fc68e673c5ad652efecccc2f480b4',
}

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def check(path, expected):
    if digest(path) != expected:
        raise ValueError(f'Source/ABI mismatch: {path}')

def build():
    for path, expected in SOURCE.items():
        check(path,expected)
    oracle = json.loads((STABLE/'BUILD.json').read_text())
    for path, sha in oracle['inputs'].items():
        check(path,sha)
    ident = str(uuid.uuid4())
    dest = HERE/'build'/ident
    dest.mkdir(parents=True)
    src = dest/'sources'
    src.mkdir()
    for name in ('driver.cpp','build_identity.h','include/env/Env.h','libsts_core.a'):
        target = src/name
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(STABLE/name,target)
    shutil.copy2(ROOT/'vendor/sts_lightspeed/bindings/sts_env.cpp',src/'sts_env.cpp')
    shutil.copy2(HERE/'fixture_pybind.cpp',src/'_fixture_setup.cpp')
    probe = (ROOT/'cpp/public_probe.cpp').read_text()
    anchor = '    selection["selected_original_slots_in_order"] = chosen;'
    assert probe.count(anchor) == 1
    addition = """    py::list displayOrder;
    if (combatSelect) {
        for (int slot : e.handDisplayOrder()) displayOrder.append(slot);
    }
    selection["candidate_hand_display_order"] = displayOrder;
"""
    (src/'sts_public_probe.cpp').write_text(probe.replace(anchor, addition+anchor))
    if sys.platform != 'darwin':
        raise RuntimeError('This verified archive was built for macOS.')
    flags = ['/usr/bin/c++','-std=c++17','-O3','-DNDEBUG','-fPIC','-fvisibility=hidden',
             '-Wno-unknown-pragmas','-bundle','-undefined','dynamic_lookup',
             '-I'+str(src/'include'),'-I'+str(src),'-I'+str(ROOT/'vendor/sts_lightspeed/include'),
             '-I'+str(ROOT/'vendor/json_include')]
    flags += shlex.split(subprocess.check_output([sys.executable,'-m','pybind11','--includes'],text=True))
    def compile_one(name):
        module = dest/(name+sysconfig.get_config_var('EXT_SUFFIX'))
        args = flags+[str(src/(name+'.cpp')),str(src/'libsts_core.a'),'-o',str(module)]
        subprocess.run(args,check=True)
        return name,dict(file=module.name,sha256=digest(module),args=args)
    with ThreadPoolExecutor(3) as pool:
        modules = dict(pool.map(compile_one,['sts_env','sts_public_probe','_fixture_setup']))
    inputs = {str(path.relative_to(ROOT)):digest(path) for path in
        [*SOURCE, HERE/'build.py', HERE/'fixture_pybind.cpp', *(p for p in src.rglob('*') if p.is_file())]}
    receipt=dict(schema='isolated-hand-pybind-v1',id=ident,stable_receipt_sha256=SOURCE[STABLE/'BUILD.json'],
                 sources=inputs,modules=modules,python=sys.version,machine=platform.machine(),training_eligible=False)
    (dest/'BUILD.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(dest/'BUILD.json',flush=True)

if __name__=='__main__':
    build()
