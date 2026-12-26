"""Publish the intact development recording and its blank-seed launch metadata."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import tarfile
from ..registered_joint_boundaries import campaign
from .audit import HERE

def run():
    root=campaign.files.HERE/'background_native/development/random11/recording'
    paths=[root/name for name in ('ACTIONS.jsonl','RESULT.json','AUTOSAVE_SEED.json','SEED.json','packets.jsonl','wire.jsonl')]
    native=list(root.glob('native_oracle/*/native_oracle.jsonl'))
    if len(native)!=1:raise ValueError('Expected a single original game process')
    paths+=native
    declaration=campaign.files.read(root/'START_INPUT.json')
    for key in ('freeze','seed_inventory'):
        del declaration[key]
    if declaration['seed_argument'] is not None:raise ValueError('No original random seed reservation')
    files={str(p.relative_to(root)):p.read_bytes() for p in paths}
    files['launch.json']=(json.dumps(declaration,indent=2)+'\n').encode()
    for data in files.values():
        if any(x in data for x in (b'/Users/',b'/private/tmp/',b'/Volumes/',b'/private/var')):
            raise ValueError('Host-specific metadata in portable replay')
    manifest={n:hashlib.sha256(b).hexdigest() for n,b in files.items()}
    box=io.BytesIO()
    with tarfile.open(fileobj=box,mode='w') as archive:
        for n,b in sorted(files.items()):
            entry=tarfile.TarInfo(n);entry.size=len(b);archive.addfile(entry,io.BytesIO(b))
    output=HERE/'ORIGINAL_RANDOM11.tar.gz'
    output.write_bytes(gzip.compress(box.getvalue(),mtime=0))
    with tarfile.open(output) as archive:
        decoded={m.name:hashlib.sha256(archive.extractfile(m).read()).hexdigest() for m in archive}
        assert decoded==manifest
    campaign.files.write(HERE/'ARCHIVE.json',dict(game=declaration['original_game'],seed_argument=None,
           source_launch_sha=campaign.files.sha(root/'START_INPUT.json'),local_paths_removed=['freeze','seed_inventory'],
           members=manifest,archive=campaign.files.sha(output)))
if __name__=='__main__':run()
