"""Replay the registered policy's first second-turn action in the original game."""
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_secret_fungus import original
from .check import HERE

def plan(case,slot,healthy):
    cfg=original.plan(case,slot,healthy)
    cfg['commands']=['play 1','choose 1','end','play 1 1','stop']
    cfg['screens']=['NONE','GRID','NONE','NONE','NONE']
    return cfg

def run():
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        (folder/'CASE_9111.json').symlink_to(original.HERE/'CASE_9111.json')
        bind(original.run,HERE=folder,plan=plan)(1)
        (HERE/'ORIGINAL_118.json.gz').write_bytes((folder/'ORIGINAL_1.json.gz').read_bytes())
if __name__=='__main__':run()
