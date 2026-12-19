"""Archive a blank-seed original run with recoverable source inputs and a portable launch record."""
import argparse
import gzip
import hashlib
import io
import json
import tarfile
from pathlib import Path
from ..registered_joint_boundaries import campaign

HERE = Path(__file__).resolve().parent
NAMES = ('ACTIONS.jsonl', 'RESULT.json', 'AUTOSAVE_SEED.json', 'SEED.json', 'packets.jsonl', 'wire.jsonl')

def archive(number):
    root = campaign.files.HERE / 'background_native/development' / f'random{number:02}' / 'recording'
    observer, = root.glob('native_oracle/*/native_oracle.jsonl')
    files = {n: (root / n).read_bytes() for n in NAMES}
    files[str(observer.relative_to(root))] = observer.read_bytes()
    declaration = campaign.files.read(root / 'START_INPUT.json')
    if declaration['seed_argument'] is not None or json.loads(files['AUTOSAVE_SEED.json'])['seed_set']:
        raise ValueError('The original must generate its own seed')
    recorded = json.loads(files['RESULT.json'])
    if recorded['trace_sha256'] != hashlib.sha256(files['ACTIONS.jsonl']).hexdigest():
        raise ValueError('Original action journal changed')
    for k in ('freeze', 'seed_inventory'):
        del declaration[k]
    files['launch.json'] = (json.dumps(declaration, indent=2) + '\n').encode()
    for name, data in files.items():
        if any(v in data for v in (b'/Users/', b'/private/tmp/', b'/Volumes/', b'/private/var')):
            raise ValueError(f'Host-specific path in {name}')
    hashes = {n: hashlib.sha256(b).hexdigest() for n, b in files.items()}
    dest = HERE / f'ORIGINAL_RANDOM{number:02}.tar.gz'
    with dest.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as packed:
        with tarfile.open(fileobj=packed, mode='w|') as tar:
            for name, body in sorted(files.items()):
                info = tarfile.TarInfo(name)
                info.size = len(body)
                tar.addfile(info, io.BytesIO(body))
    with tarfile.open(dest) as tar:
        if {m.name: hashlib.sha256(tar.extractfile(m).read()).hexdigest() for m in tar} != hashes:
            raise ValueError('Archived game differs from source')
    campaign.files.write(HERE/f'ARCHIVE_{number:02}.json', dict(
        game=declaration['original_game'], seed_argument=None,
        source_launch_sha=campaign.files.sha(root/'START_INPUT.json'),
        local_paths_removed=['freeze','seed_inventory'], members=hashes, archive=campaign.files.sha(dest)))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('number', type=int)
    archive(parser.parse_args().number)
