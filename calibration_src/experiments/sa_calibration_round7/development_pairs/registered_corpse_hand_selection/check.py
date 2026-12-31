import gzip,json,sys
from concurrent.futures import ProcessPoolExecutor
from . import capture,candidate
from ..following_combat.capture import replay,step
def run(i):
    rows=capture.survey.d.read(capture.survey.HERE/'SOURCE_48.json')['cases'];c=next(x for x in rows if x['index']==i)
    a=json.loads(gzip.decompress((capture.survey.old.NEW/c['path']).read_bytes()))['row']['actions']
    e,s,f=replay(candidate,c['job'],a);print(i,f.page,list(f.action_gaps),[k for k,on in enumerate(f.supported_actions) if on],flush=True)
    if any(f.supported_actions):
        legal=[a for a,b in enumerate(f.supported_actions) if b and 110<=a<170]
        if legal:
            f=step(s,f,legal[0]);print('pick',i,f.page,list(f.action_gaps),[k for k,on in enumerate(f.supported_actions) if on],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(run,map(int,sys.argv[1:])))
