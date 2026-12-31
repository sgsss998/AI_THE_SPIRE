"""Check the same shared rule against each witnessed monster and both independent original choices."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_repeat_black_star import paired as base
from . import candidate
from .source import HERE,files

ROOTS={18:HERE.parent/'registered_ectoplasm_next_fight',20:HERE.parent/'registered_ectoplasm_city_loot',22:HERE}
def run(floor,branch):
    source=ROOTS[floor]
    with TemporaryDirectory() as temp:
        root=Path(temp)
        for name in ('INPUT_5965.json',f'ORIGINAL_5965_{branch}.json'):
            (root/name).write_bytes((source/name).read_bytes())
        bind(base.run,HERE=root,candidate=candidate)(5965,branch)
        record=files.read(root/f'PAIRED_5965_{branch}.json')
    assert record['matched'] and record['first'] is None and record['ended_on_record']
    assert record['original']==files.sha(source/f'ORIGINAL_5965_{branch}.json')
    files.write(HERE/f'PAIRED_F{floor}_{branch}.json',record)

if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('floor',type=int,choices=ROOTS);cli.add_argument('branch',choices=('bowl','card'))
    a=cli.parse_args();run(a.floor,a.branch)
