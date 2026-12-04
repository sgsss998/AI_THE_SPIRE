from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_child_split_lifecycle import natural as old
from . import candidate
from .paired import HERE

source=SimpleNamespace(**dict(vars(old.source),HERE=HERE))
geometry=old.parent.geometry_for(candidate.runtime,old.geometry)
geometry.tail=old.geometry.tail
worker=old.parent.receipts.build(geometry)
play=bind(old.play,source=source,candidate=candidate,geometry=geometry,worker=worker)
def one(i):return play(i)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(one,(6382,8100)))
