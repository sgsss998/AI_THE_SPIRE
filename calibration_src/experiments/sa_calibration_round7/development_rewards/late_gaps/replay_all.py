from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from experiments.sa_calibration_round6.reference import write,sha
from . import current_survey
from .survey import HERE,cases
if __name__=='__main__':
    inputs=cases()
    with ProcessPoolExecutor(3) as p:data=list(p.map(current_survey.probe,inputs))
    sources={name:sha(HERE/(name+'.py')) for name in ['box_boss','box_purses','elite_bottle','wheel_purses','menus','keys']}
    write(HERE/'REPLAY_OFFICIAL.json',dict(sources=sources,cases=data))
    print(Counter((r['family'],r['page']) for r in data),[(r['seed'],r.get('error'),r.get('gaps')) for r in data if r.get('gaps') or not r.get('actions')])
