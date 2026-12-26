"""Repeat each new public run and preserve its first subsequent different boundary, if any."""
from concurrent.futures import ProcessPoolExecutor
from ..registered_reward_and_selection import run as prior
from ..registered_selection_controls import natural as older, timing
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from types import SimpleNamespace
from . import source,edition
import sys
src=SimpleNamespace(HERE=source.HERE,files=source.files,hand=source.old.hand)
trial=bind(older.one,edition=edition,geometry=edition.geometry,source=src,build=timing.build)
def one(c):
    c=dict(c,source_route=c['route']);return trial(c)
if __name__=='__main__':
    ids=set(map(int,sys.argv[1:]));cases=[c for c in source.cases() if not ids or c['index'] in ids]
    with ProcessPoolExecutor(max_workers=2) as pool:list(pool.map(one,cases))
