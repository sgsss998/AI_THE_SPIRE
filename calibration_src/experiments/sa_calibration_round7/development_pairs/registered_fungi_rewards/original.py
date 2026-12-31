"""Let the retail Mushrooms event award its own gold, relic, potion and card group."""
import gzip,json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..event_deck_selection import live
from ..mushroom_statue_loot import original as old
from .source import HERE,files,indices

def run(index,branch):
    path=HERE/f'SOURCE_{index}.json';s=files.read(path)
    assert index in indices()
    kinds=[c['kind'] for c in s['choices']];plan=['gold','mushroom']
    if 'POTION' in kinds and not any(x[0]=='Sozu' for x in s['relics']):plan.append('potion')
    plan+=['card','take0','leave']
    if branch=='alternate':plan=['card','take2','mushroom','gold','leave']
    elif branch=='sozu':
        assert any(x[0]=='Sozu' for x in s['relics']) and 'POTION' in kinds
        plan=['potion','gold','mushroom','card','back','leave']
    elif branch=='potion':
        assert not any(x[0]=='Sozu' for x in s['relics']) and 'POTION' in kinds
        plan=['potion','try0','drop0','gold','card','back','leave']
    elif branch=='skip':plan=['leave']
    elif branch!='claim':raise ValueError(branch)
    cfg=dict(seed=str(s['job']['seed']),stats=s['stats'],keys=list(map(bool,s['stats'][12:15])),
             held=s['relics'],belt=s['belt'],deck=s['deck'],event_misc=s['event'][0]['streams']['misc'],
             reward_rng=s['reward_before'],choices=plan)
    def prepare(root,display):
        (root/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.mushrooms='+str(root)]
    template=(old.HERE/'MushroomFight.java').read_text()
    a=template.index('            player.relics.clear();')
    b=template.index('            AbstractDungeon.overlayMenu.proceedButton.hide();',a)
    java=template[:a]+(HERE/'Inventory.inc').read_text()+template[b:]
    with TemporaryDirectory() as t:
        rf=Path(t)/'MushroomFight.java';rf.write_text(java)
        peer=old.HERE/'peer.py'
        result=live.run(s['job']['seed'],f'fungi-rewards-{index}-{branch}',[rf],peer,prepare)
        result.update(source_position=files.sha(path),peer=files.sha(peer),event_template=files.sha(old.HERE/'MushroomFight.java'))
    dest=HERE/f'RETAIL_{index}_{branch}.json.gz'
    dest.write_bytes(gzip.compress(json.dumps(result).encode(),mtime=0))
    print(index,branch,result['rows'][0]['options'],result['rows'][-1]['screen'],flush=True)

if __name__=='__main__':
    for branch in sys.argv[1:]:
        i,b=branch.split(':');run(int(i),b)
