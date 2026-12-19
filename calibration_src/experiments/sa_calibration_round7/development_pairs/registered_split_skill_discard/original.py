"""Drive the original from a living Boss to the real discard and then choose a physical card."""
from time import monotonic,sleep
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_split_discard import original as previous
from ..registered_retired_turns import retained
from . import source
def run():
    until=monotonic()+2400
    while not any(retained.ROOT.glob('ORIGINAL_1826*')) or not all((source.HERE/f'CASE_{i}.json').is_file() for i in source.IDS):
        if monotonic()>until:raise TimeoutError('Preceding original or full Boss prefix not ready')
        sleep(5)
    for i in source.IDS:
        try:bind(previous.run,source=source)(i)
        except (RuntimeError,ValueError) as ex:
            p=source.Path(str(ex))
            if p.is_file():(source.HERE/f'ORIGINAL_{i}_diagnostic.txt').write_bytes(p.read_bytes())
            print('stopped',i,repr(ex),flush=True)
if __name__=='__main__':run()
