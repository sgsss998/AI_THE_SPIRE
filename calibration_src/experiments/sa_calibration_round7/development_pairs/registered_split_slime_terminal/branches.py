from concurrent.futures import ProcessPoolExecutor
import json,gzip
from . import edition
from ..registered_match_recording import slime_model as model

def one(spec):
    hp,target,wait=spec;d=model.run(edition,hp,target,wait)
    label='surviving' if hp else 'lethal' if target is None else 'target'+str(target)
    p=edition.HERE/('MODEL_'+label+'.json.gz')
    p.write_bytes(gzip.compress(json.dumps(d).encode(),mtime=0))
    n=d['frames'][290];print(label,n['count'],n['hp'],n['done'],len(d['negative']),flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(one,((0,None,False),(14,None,False),(0,0,False),(0,6,True))))
