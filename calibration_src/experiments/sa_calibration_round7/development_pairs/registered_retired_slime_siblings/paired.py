from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_child_split_lifecycle import paired as original
from . import candidate
HERE=Path(__file__).resolve().parent
def test(i):
    db=original.source.survey.campaign
    def read(p):
        return db.read(original.source.HERE/p.name) if p.parent==HERE and p.name.startswith(('CASE_','ORIGINAL_')) else db.read(p)
    def sha(p):return db.sha(original.source.HERE/p.name) if p.parent==HERE and p.name.startswith(('CASE_','ORIGINAL_')) else db.sha(p)
    database=SimpleNamespace(**dict(vars(db),read=read,sha=sha))
    survey=SimpleNamespace(**dict(vars(original.source.survey),campaign=database))
    local=SimpleNamespace(**dict(vars(original.source),HERE=HERE,survey=survey))
    def wrap(previous):return candidate.wrap(candidate.base.wrap(previous))
    current=SimpleNamespace(**dict(vars(candidate),base=candidate.base.base,wrap=wrap))
    return bind(original.test,candidate=current,source=local)(i)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(test,(6382,8100)))
