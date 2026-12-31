import json,sys
from ... import campaign
from ..event_deck_selection import live
from .inspect_cases import HERE

def run(pick):
    if pick not in range(4):raise ValueError('Unknown original choice')
    case=next(r for r in campaign.read(HERE/'ORIGINS.json')['cases'] if r['index']==603)
    plan=dict(seed=case['job']['seed'],rng=list(map(str,case['source']['rng_before'])),offers=case['offers'],pick=pick)
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(plan,display=display)))
        return ['-Dr7.discovery='+str(root)]
    out=live.run(plan['seed'],'discovery-after-casualty-'+str(pick),[HERE/'SlimeOffer.java'],HERE/'peer.py',prepare)
    assert len(out['rows'])==4
    out['plan']=plan
    campaign.write(HERE/f'ORIGINAL_603_{pick}.json',out)
    print(pick,out['rows'][2]['offered'],out['rows'][-1]['hand'],flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
