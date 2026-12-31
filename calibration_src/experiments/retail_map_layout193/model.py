"""Probe only the same pinned observation-v4 core and headers used by the public A193 model."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from experiments.policy_backend_hand_order.candidate import PINNED_BUILD,PINNED_SHA
from silent_env.observation import schema

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
ROOM={schema()['enums']['Room'][k]+1:c for k,c in [('SHOP','$'),('REST','R'),('EVENT','?'),('ELITE','E'),('MONSTER','M'),('TREASURE','T'),('BOSS','B')]}


def build():
    assert sha256(PINNED_BUILD.read_bytes()).hexdigest()==PINNED_SHA
    sources=PINNED_BUILD.parent/'sources'
    lib=sources/'libsts_core.a'
    hdr=sources/'include/env/Env.h'
    pins=json.loads(PINNED_BUILD.read_bytes())['sources']
    for f in (lib,hdr):assert sha256(f.read_bytes()).hexdigest()==pins[str(f.relative_to(PROJECT))]
    exe=HERE/'layout'
    subprocess.run(['/usr/bin/c++','-std=c++17','-O2','-DNDEBUG','-Wno-shift-count-overflow',
                    '-I'+str(sources/'include'),'-I'+str(PROJECT/'vendor/sts_lightspeed/include'),
                    '-I'+str(PROJECT/'vendor/json_include'),str(HERE/'layout.cpp'),str(lib),'-o',str(exe)],check=True)
    return exe


def layout(seed,act,held,exe):
    u=seed%(1<<64)
    m=json.loads(subprocess.check_output([str(exe),str(u),str(act),str(int(held))]))
    assert (m['act'],m['seed'],m['size'],m['map_offset'],len(m['nodes']))==(act,u,1761,112,105)
    return m
