from concurrent.futures import ProcessPoolExecutor
import sys
from . import candidate,capture,survey
from ..following_combat.capture import replay,step

def run(i):
    c=next(x for x in survey.campaign.read(survey.HERE/'SOURCE_52.json')['cases'] if x['index']==i)
    actions=capture.recover(c);e,s,f=replay(candidate,c['job'],actions[:-1]);f=step(s,f,actions[-1])
    return i,f.action_gaps,[j for j,x in enumerate(f.supported_actions) if x]
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:
        for result in pool.map(run,map(int,sys.argv[1:])):print(result,flush=True)
