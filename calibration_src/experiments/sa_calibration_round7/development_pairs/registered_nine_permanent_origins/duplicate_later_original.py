"""Restore the later Duplicator, including the empty bottle whose original card still exists through the relic pointer."""
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from .position import HERE
from ..event_deck_selection import live
from ... import campaign as files

def run(pos):
    path=HERE/'LATER_DUPLICATOR_9734.json';q=files.read(path);v=q['before']
    astro=files.read(HERE/'ASTRO_9734_consume-bottle.json');old=astro['rows'][-1]['bottle']
    assert old['pointer_index']==-1 and old['face']=='Neutralize' and old['flagged']==[] and not any(v['refs'])
    classes={r['id']:r['cls'] for r in files.read(HERE.parent/'registered_bandit_mask_loot/ORIGINAL_HOOKS.json')['relics'].values()}
    cfg=dict(seed=str(q['job']['seed']),stats=v['stats'],keys=v['keys'],belt=v['belt'],held=[[classes[k],n+1] for k,n in v['held']],deck=[c[:2] for c in v['master']],refs=v['refs'],rng=list(map(str,v['rng'])),event='shrines.Duplicator',position=pos)
    original=HERE.parent/'event_deck_selection/EventPosition.java';anchor='AbstractCard card=p.masterDeck.group.get(cfg.getAsJsonArray("refs").get(type).getAsInt()-1);'
    text=original.read_text();assert text.count(anchor)==1
    replacement='int ref=cfg.getAsJsonArray("refs").get(type).getAsInt();\n                AbstractCard card=(ref==0 && type==0) ? CardLibrary.getCopy("Neutralize",1,0) : p.masterDeck.group.get(ref-1);'
    def setup(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dspire.r7.eventcards='+str(root/'plan')]
    with TemporaryDirectory() as tmp:
        java=Path(tmp)/'EventPosition.java';java.write_text(text.replace(anchor,replacement))
        out=live.run(q['job']['seed'],f'duplicate-9734-{pos}',[java],HERE.parent/'registered_duplicator/peer.py',setup)
    rows=[r['state'] for r in out['rows']];a,b=rows[0],rows[-1];grid=rows[1]
    assert b['screen']=='MAP' and a['stats']==b['stats'] and grid['cards']==a['deck']
    assert b['deck'][:-1]==a['deck'] and b['deck'][-1][:2]==a['deck'][pos][:2] and b['deck'][-1][2] not in {c[2] for c in a['deck']}
    out.update(position=pos,index=9734,input=files.sha(path),empty_bottle_witness=files.sha(HERE/'ASTRO_9734_consume-bottle.json'))
    files.write(HERE/f'DUPLICATE_9734_{pos}.json',out);print(pos,a['held'],b['held'],flush=True)
if __name__=='__main__':
    for pos in map(int,sys.argv[1:]) if sys.argv[1:] else (0,1,2):run(pos)
