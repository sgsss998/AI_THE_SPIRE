import gzip,json
from . import baseline,edition
from .register import HERE
from ..combined_combat_belts import campaign as runner

def run():
    out=[]
    for case in baseline.cases():
        idx,data=runner.worker(case['job'],edition.__name__,2000)
        result=json.loads(data)
        prefix=case['prefix']
        matched=result['actions'][:len(prefix)]==prefix
        journal=HERE/f'route-{idx}.json.gz'
        journal.write_bytes(gzip.compress(json.dumps(result,separators=(',',':')).encode(),mtime=0))
        item=dict(index=idx,seed=case['seed'],source_floor=case['floor'],source_inputs=len(prefix),prefix_matched=matched,matched_repeat=result['determinism']['matched'],
                  end_floor=result['engine_floor'],end_inputs=len(result['actions']),outcome=result['reason'],page=result['page'],cause=result['cause'],trace=result['trace_sha256'])
        assert item['matched_repeat'];out.append(item)
        print('route',idx,matched,item['outcome'],item['end_floor'],item['end_inputs'],item['cause'],flush=True)
    (HERE/'ROUTES.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':run()
