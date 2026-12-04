from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.sa_calibration_round6.reference import write,sha
from . import early_boss,route_recovery
from .survey import HERE
def run(task):return _local_dependencies(route_recovery.run,early_chests=early_boss)(task)
def cases():
    for name in ('after-f16-140.json','after-f8-145.json'):
        for path in ([],['potion'],['gold'],['show0','back']):yield name,path
        if name=='after-f16-140.json':
            for before in (['returned','gold'],['gold','returned']):yield name,before
            for y in ('show0','show1'):
                for j in range(3):yield name,['potion','gold','returned',y,'card'+str(j),'show0','card'+str((j+1)%3)]
        else:
            for j in range(3):yield name,['gold','potion','show0','card'+str(j)]
if __name__=='__main__':
    with ProcessPoolExecutor(3) as p:data=list(p.map(run,cases()))
    write(HERE/'THREE_KEYS.json',dict(purses=sha(HERE/'wheel_purses.py'),boss=sha(HERE/'box_boss.py'),
        original_wheel=sha(HERE/'RETAIL.json'),original_boss=sha(HERE.parent/'encounters/RETAIL.json'),
        independent=sha(route_recovery.SOURCE/'THREE_KEYS_F18.json'),routes=data))
    print(len(data),sum(len(r['steps']) for r in data))
