from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import write
from ...death_family.verify import to
from ...wall.verify import legal
from ..deep import session as deep
from . import survey
from .verify import cases
def make_engine():return deep.install(survey.make_engine())
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    s=survey.make_session(e);old=s.project;s.project=lambda f:deep.project(old(f),e)
    return s
def run(task):
    from . import baseline
    family,r=task
    e,s,f=to(baseline,r['seed'],r['actions'])
    return dict(seed=r['seed'],batch=family,page=f.page,legal=legal(f),gaps=f.action_gaps)
if __name__=='__main__':
    with ProcessPoolExecutor(3) as p:rs=list(p.map(run,cases()))
    write(survey.HERE/'BEFORE.json',rs)
    print(len(rs),sum(not r['legal'] for r in rs),sum(bool(r['gaps']) for r in rs),flush=True)
