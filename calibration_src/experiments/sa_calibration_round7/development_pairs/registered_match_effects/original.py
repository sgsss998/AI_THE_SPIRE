"""Restore actual opening RNG and invent no tiles. Independently run two correct pairs and a miss on each retained board."""
import json
from . import source
from ..matching_inventory.retail import lookup
from ..event_deck_selection import live

PLANS={
    3637:{'parasite':('continue','open','tile6','tile11'),'miss':('continue','open','tile0','tile1')},
    4368:{'dropped_midway':('try0','continue','open','tile4','drop0','tile6'),
          'kept':('continue','open','try0','tile0','tile8'),'discarded_intro_miss':('drop0','continue','open','tile0','tile1')}
}

def run(i,label,refresh=False):
    folder=source.HERE
    path=folder/f'CASE_{i}.json'
    c=source.campaign.read(path)
    cfg={k:c[k] for k in ('seed','hp','floor','act','keys','card_rng','deck')}
    cfg.update(held=[[lookup('relics',name),counter] for name,counter in c['relics']],
               potions=[lookup('potions',name) for name in c['belt']])
    ops=PLANS[i][label]
    tiles=[int(x[4:]) for x in ops if x.startswith('tile')]
    def prepare(root,display):
        (root/'config').write_text(json.dumps(cfg))
        (root/'plan').write_text(json.dumps(dict(display=display,floor=c['floor'],ops=ops,match=c['layout'][tiles[0]]==c['layout'][tiles[1]])))
        return ['-Dspire.r7.matchPosition='+str(root/'config'),'-Dspire.r7.encounter='+str(root/'config')]
    outfile=folder/f'RETAIL_{i}_{label}.json'
    if outfile.exists() and not refresh:
        prior=source.campaign.read(outfile)
        assert prior['case']==source.campaign.sha(path) and prior['peer']==source.campaign.sha(folder/'peer.py')
        return
    r=live.run(c['seed'],f'registered-match-{i}-{label}',[folder/'RetainedBoard.java',folder/'BoardObjects.java'],folder/'peer.py',prepare)
    r.pop('last',None)
    r.update(case=source.campaign.sha(path),peer=source.campaign.sha(folder/'peer.py'),inputs=ops,initial=cfg)
    source.campaign.write(outfile,r)
    print(i,label,len(r['rows']),r['errors'],flush=True)

if __name__=='__main__':
    import sys
    for i,plans in PLANS.items():
        for label in plans:run(i,label,refresh='--refresh' in sys.argv)
