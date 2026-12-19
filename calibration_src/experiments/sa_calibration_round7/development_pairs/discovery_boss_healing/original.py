import json
import sys
from .sources import HERE,ARCHIVE
from ... import campaign
from ..event_deck_selection import live

HAND={1008:['Deadly Poison','Catalyst','Defend_G','Survivor'],4939:['Defend_G','Defend_G','AscendersBane','Defend_G']}
def run(index,pick):
    case=next(r for r in campaign.read(ARCHIVE/'ORIGINS.json')['cases'] if r['index']==index)
    plan=dict(index=index,seed=case['job']['seed'],rng=list(map(str,case['source']['rng_before'])),offers=case['offers'],pick=pick,hand=HAND[index])
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(plan,display=display)))
        return ['-Dr7.offeredges='+str(root)]
    fixture=HERE/'slime_fixture' if index==4939 else HERE
    out=live.run(plan['seed'],f'offer-edges-{index}-{pick}',[fixture/'OfferRoom.java'],fixture/'peer.py',prepare)
    campaign.write(HERE/f'ORIGINAL_{index}_{pick}.json',dict(plan=plan,**out))
    print(index,pick,[(r['hp'],r['actorHp'],r['screen']) for r in out['rows']],flush=True)
if __name__=='__main__':
    for index in (list(map(int,sys.argv[1:])) or [4939,1008]):
        for pick in range(4):
            if not (HERE/f'ORIGINAL_{index}_{pick}.json').exists():run(index,pick)
