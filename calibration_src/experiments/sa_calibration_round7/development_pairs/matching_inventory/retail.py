"""Create the physical retail event for each retained board, and retain the result of choosing a matching pair."""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
import json,re,zipfile
from .positions import HERE
from ... import campaign
from ...background_native.offscreen_probe import R6
from ...deep_events.v70_encounters.sample import HERE as SAMPLE
from ..discovery_mechanics import live,survey
from ..elite_modifiers.original import JAVA
ALIASES=dict(JAVA,WEAK_POTION='WeakenPotion',PHILOSOPHERS_STONE='PhilosopherStone',SNECKO_SKULL='SnakeSkull',
             FROZEN_EGG='FrozenEgg2',FRUIT_JUICE='FruitJuice',POTION_OF_CAPACITY='PotionOfCapacity',
             ANCIENT_TEA_SET='AncientTeaSet',REGAL_PILLOW='RegalPillow',NLOTHS_GIFT='NlothsGift', LEES_WAFFLE='Waffle',DISTILLED_CHAOS='DistilledChaosPotion')
def norm(s):return re.sub('[^a-z0-9]','',s.lower())
@lru_cache
def classes(kind):
    prefix='com/megacrit/cardcrawl/'+kind+'/'
    with zipfile.ZipFile(R6/'game/desktop-1.0.jar') as jar:
        names=[f[len(prefix):-6] for f in jar.namelist() if f.startswith(prefix) and f.endswith('.class') and '$' not in f]
    return {norm(n):n for n in names if '/' not in n}
def lookup(kind,key):
    if not key:return None
    return classes(kind)[norm(ALIASES.get(key,key))]
def one(i):
    path=HERE/f'CASE_{i}.json';case=campaign.read(path)
    dest=HERE/f'RETAIL_{i}.json'
    if dest.exists():
        saved=campaign.read(dest)
        assert saved['source_case']==campaign.sha(path) and saved['fixture_sources']['RetainedBoard.java']==campaign.sha(HERE/'RetainedBoard.java')
        return saved
    cfg={k:case[k] for k in ('seed','hp','floor','keys','card_rng','deck')}
    cfg.update(held=[[lookup('relics',r),n] for r,n in case['relics']],potions=[lookup('potions',p) for p in case['belt']])
    def prepare(root,display):
        (root/'config').write_text(json.dumps(cfg))
        (root/'plan').write_text(json.dumps(dict(display=display,floor=case['floor'],drop=next((k for k,x in enumerate(case['belt']) if x),None),layout=case['layout'])))
        return ['-Dspire.r7.matchPosition='+str(root/'config'),'-Dspire.r7.encounter='+str(root/'config')]
    result=live.run(case['seed'],'wide-board-'+str(i),[HERE/'RetainedBoard.java',HERE/'BoardObjects.java'],HERE/'peer.py',prepare)
    rows=[r for r in result['rows'] if not r.get('sent','').startswith('potion')];board=rows[2]['board']['actual'];won=board[rows[2]['clicked']]
    checks=dict(layout=board==[card for card,up in case['layout']],original_tiles=list(zip(board,rows[2]['board']['upgrades'])),initial_deck=rows[0]['deck']==cfg['deck'],
            acquired=rows[-1]['deck'][len(cfg['deck']):],unchanged_previous_deck=rows[-1]['deck'][:len(cfg['deck'])]==cfg['deck'],
            initial_resources=rows[0]['hp']==cfg['hp'],resources_after=rows[-1]['hp'],original_won_card=won,
            attempts=rows[-1]['board']['attempts'],remaining=len(rows[-1]['options']))
    result.update(comparison=checks,source_case=campaign.sha(path),initial=cfg)
    campaign.write(dest,result)
    print(i,checks['layout'],won,checks['acquired'],checks['resources_after'],flush=True)
    return result
def run(indices):
    def attempt(index):
        try:one(index)
        except Exception as err:
            print('unresolved',index,repr(err),flush=True)
    with ThreadPoolExecutor(1) as pool:list(pool.map(attempt,indices))
if __name__=='__main__':
    import sys
    indices=map(int,sys.argv[1:]) if len(sys.argv)>1 else campaign.read(HERE/'POSITIONS.json')['indices']
    run(indices)
