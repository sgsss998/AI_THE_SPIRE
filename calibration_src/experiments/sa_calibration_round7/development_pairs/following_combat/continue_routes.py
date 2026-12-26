import json
from . import capture,edition
from ...late_shops.courier.training import admission,campaign

def run():
    results=[]
    for path in sorted(capture.HERE.glob('[0-9]*.json')):
        src=capture.campaign.read(path);j=src['job']
        idx,data=campaign.worker(j,edition.__name__,2000);r=json.loads(data)
        admission.check_process(r,j)
        assert idx==j['index'] and r['determinism']['matched'] and r['actions'][:len(src['actions'])]==src['actions']
        assert len(r['actions'])>len(src['actions'])
        result=dict(seed=r['seed'],strategy=r['strategy'],original_prefix=len(src['actions']),amount=len(r['actions']),
                    floor=r['engine_floor'],ending=r['reason'],cause=r['cause'],page=r['page'],partial=r['incomplete_action_sets'],
                    semantic_counts=r['semantic_counts'],actions=r['actions'],repeat=r['determinism'],process=r['process_rng'])
        capture.campaign.write(capture.HERE/f"NEXT-{r['seed']}.json",result);results.append(result)
        print(r['seed'],r['reason'],r['engine_floor'],len(r['actions']),r['page'],r['cause'],flush=True)
    return results
if __name__=='__main__':run()
