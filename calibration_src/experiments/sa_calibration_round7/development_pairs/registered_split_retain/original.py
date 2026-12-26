from time import monotonic, sleep
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_child_split_lifecycle import original as old
from . import source
def run():
    until=monotonic()+2400;earlier=source.HERE.parent/'registered_split_skill_discard'/'ORIGINAL_4704_discard_110_172.json'
    while not earlier.is_file() or not (source.HERE/'CASE_5691.json').is_file():
        if monotonic()>until:raise TimeoutError('Earlier original game or signed prefix unfinished')
        sleep(4)
    # Original moves in this specific archived fight must retain their original Slam slot/current move.
    (source.HERE/'peer.py').write_bytes((old.source.HERE/'peer.py').read_bytes())
    source_stub=SimpleNamespace(HERE=source.HERE,survey=old.source.survey)
    for branch in ('5691-retail_110_172','5691-retail_172'):
        try:bind(old.run,source=source_stub)(branch)
        except RuntimeError as ex:
            p=Path(str(ex))
            if p.is_file():(source.HERE/f'{branch}_diagnostic.txt').write_bytes(p.read_bytes())
            print(branch,str(ex),flush=True)
if __name__=='__main__':run()
