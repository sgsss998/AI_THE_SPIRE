"""Run the four alternatives offered after Neutralize in the original installed game."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_secret_fungus import original
from ..registered_secret_fungus_turn import next_input
import sys
HERE=Path(__file__).resolve().parent
BRANCHES={1:'play 2',3:'play 4',22:'play 3 1',170:'end'}
def run(a):
    def plan(case,slot,healthy):
        cfg=next_input.plan(case,slot,healthy);cfg['commands'][-1:]=[BRANCHES[a],'stop'];cfg['screens'].append('NONE')
        return cfg
    with TemporaryDirectory() as tmp:
        root=Path(tmp);(root/'CASE_9111.json').symlink_to(original.HERE/'CASE_9111.json')
        bind(original.run,HERE=root,plan=plan)(1)
        (HERE/f'RETAIL_{a}.json.gz').write_bytes((root/'ORIGINAL_1.json.gz').read_bytes())
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(run,map(int,sys.argv[1:]) if len(sys.argv)>1 else BRANCHES))
