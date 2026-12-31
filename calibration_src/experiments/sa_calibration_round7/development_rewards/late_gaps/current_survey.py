from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import json
from experiments.sa_calibration_round6.reference import write
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import survey,bottle_build,box_purses,wheel_purses,box_boss

def make_engine():return box_boss.install(wheel_purses.install(box_purses.install(bottle_build.make_engine())))
def make_session(engine):
    s=bottle_build.make_session(engine);old=s.project
    s.project=lambda f:box_boss.project(wheel_purses.project(box_purses.project(old(f),engine),engine),engine)
    return s
def probe(task):
    from . import current_survey
    return _local_dependencies(survey.job,build=current_survey)(task)
def main():
    path=survey.HERE/'CURRENT.json'
    old=json.loads(path.read_text()) if path.exists() else []
    done={(r['family'],r['seed']) for r in old}
    tasks=[t for t in survey.cases() if (t[0],t[2]['seed']) not in done]
    with ProcessPoolExecutor(3) as p:data=list(p.map(probe,tasks))
    write(path,old+data)
    print(Counter((r['family'],r['page']) for r in old+data),flush=True)
    print([(r['family'],r['seed'],r.get('error'),r.get('held'),r.get('offers')) for r in old+data if r.get('gaps') or not r.get('actions')],flush=True)
if __name__=='__main__':main()
