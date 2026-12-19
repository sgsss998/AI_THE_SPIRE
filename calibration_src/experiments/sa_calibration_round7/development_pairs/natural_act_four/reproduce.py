"""Verify the published file hashes and replay the winning route without modifying any project file."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from . import act_four,arena

def verify():
    root=arena.HERE;release=json.loads((root/'FILES.json').read_bytes())
    for name,expected in release['files'].items():
        actual=sha256((root/name).read_bytes()).hexdigest()
        if actual!=expected:raise ValueError(f'Changed file {name}')
    with TemporaryDirectory() as temp:
        for route,receipt in [('ACT4_FIRST_PUBLIC.json','ACT4_VERIFIED.json'),('991784430-beyond-gate.json','ACT4_FURTHEST.json')]:
            output=Path(temp)/receipt
            result=act_four.verify(route,str(output))
            if output.read_bytes()!=(root/receipt).read_bytes():raise ValueError(f'Different replay for {route}')
            print(len(result['actions']),result['ending']['resources'],result['ending']['won'],result['action_frames_sha256'],flush=True)
if __name__=='__main__':verify()
