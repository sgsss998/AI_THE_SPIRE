"""Check a real stopped 703/704 snapshot by finishing its one missing job in isolation."""

import contextlib
import gzip
import io
import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import campaign, fixed704, resume704


def check(directory, edition):
    frozen = campaign.files.read(directory/'RESULT.json')
    digest = frozen['archive_sha256']
    with TemporaryDirectory() as isolated:
        home = Path(isolated)
        stage = home/'regression'/directory.name
        target = stage/'process-checkpoints'
        target.mkdir(parents=True)
        copyfile(directory/'process-manifest.json', stage/'process-manifest.json')
        packets = sorted((directory/'process-checkpoints').glob('*.json.gz'))
        if len(packets) != 704:
            raise ValueError('A complete reference cohort is required')
        # Use a real completed job while preserving every other original, including cap outcomes.
        missing = 0
        for i, original in enumerate(packets):
            if i != missing:
                copyfile(original, target/original.name)
        fake = SimpleNamespace(**vars(fixed704.original))
        fake.HERE = home
        restart = bind(fixed704.main, original=fake)
        witness_path = target/packets[1].name
        row = json.loads(gzip.decompress(witness_path.read_bytes()))
        row['row']['repeat']['process_initial_words'].reverse()
        witness_path.write_bytes(gzip.compress(fixed704.encoded(row), mtime=0))
        try:
            resume704.run(edition, 1, home=home, execute=restart)
        except ValueError as error:
            if str(error) != 'The two fixed runs did not use the registered process state':
                raise
            negative = str(error)
        else:
            raise AssertionError('Exchanged process state was accepted')
        copyfile(packets[1], witness_path)
        with contextlib.redirect_stdout(io.StringIO()):
            resume704.run(edition, 1, home=home, execute=restart)
        repeated = campaign.files.read(stage/'RESULT.json')
        if repeated['registration_sha256'] != frozen['registration_sha256'] or repeated['archive_sha256'] != digest:
            raise AssertionError('Resuming a missing game did not recreate the original evidence')
        return dict(existing_checkpoints=703,rerun_jobs=1,rerun_index=missing,workers=1,
                    mismatch_rejection=negative,registration_sha256=repeated['registration_sha256'],
                    independently_regenerated_archive_sha256=repeated['archive_sha256'])


if __name__=='__main__':
    from .... import courier_process_sales as release
    directory=campaign.files.HERE/'regression'/release.interface_signature().state_sha256
    record=check(directory,release.__name__)
    campaign.files.write(Path(__file__).parent/'RESTART.json',record)
    print(record)
