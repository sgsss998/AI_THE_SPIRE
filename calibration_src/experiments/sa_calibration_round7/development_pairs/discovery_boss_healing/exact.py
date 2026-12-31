import json
from .sources import HERE,ARCHIVE,campaign
from ..event_deck_selection import live
def run(late):
    src=next(r for r in campaign.read(ARCHIVE/'ORIGINS.json')['cases'] if r['index']==4939)
    cfg=dict(index=4939,seed=src['job']['seed'],rng=list(map(str,src['source']['rng_before'])),offers=src['offers'],pick=3,late=late,
       hand=['Defend_G','Defend_G','Strike_G','AscendersBane','Strike_G','Defend_G','Neutralize'])
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.offeredges='+str(root)]
    folder=HERE/'slime_exact'
    result=live.run(cfg['seed'],'exact-slime-queue-'+str(late),[folder/'OfferRoom.java'],folder/'peer.py',prepare)
    campaign.write(HERE/('EXACT_SLOW.json' if late else 'EXACT.json'),dict(plan=cfg,**result))
    print(late,[(r.get('command'),r['hp'],r['actorHp'],r['powers'][0],r['gone']) for r in result['rows']],flush=True)
if __name__=='__main__':
    for late in (False,True):run(late)
