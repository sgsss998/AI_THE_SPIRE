"""Read all the known relic classes and check which callbacks may affect a reward claim."""
from pathlib import Path
from zipfile import ZipFile
from experiments.common_relic193.pools import core_pools
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from experiments.sa_calibration_round6.reference import sha,write
from .survey import HERE
HOOKS=('onGainGold','onObtainCard','onPreviewObtainCard','onMasterDeckChange','changeNumberOfCardsInReward')
def run():
    assert sha(JAR)==RETAIL
    with ZipFile(JAR) as z:
        lookup={Path(p).stem.lower():Path(p).stem for p in z.namelist() if p.startswith('com/megacrit/cardcrawl/relics/') and '$' not in p and p.endswith('.class')}
    wire,_=core_pools()
    keys={key:lookup[stem] for key,n in wire.items() if (stem:=('SneckoSkull' if key=='SNECKO_SKULL' else n.replace(' ','')).lower()) in lookup}
    keys['RING_OF_THE_SNAKE']='SnakeRing'
    methods=dump(tuple('relics.'+k for k in keys.values())+('relics.AbstractRelic','characters.AbstractPlayer','dungeons.AbstractDungeon','screens.CombatRewardScreen'))
    records={}
    for k,n in keys.items():
        d=methods['relics.'+n];base=d.get('<init>()V',[])
        if not any('relics.AbstractRelic.<init>' in line for line in base):continue
        records[k]=[h for h in HOOKS if any(m.split('(')[0]==h for m in d)]
    for k in ('DREAM_CATCHER','FOSSILIZED_HELIX','NECRONOMICON','WHETSTONE','RING_OF_THE_SNAKE'):assert records[k]==[]
    assert records['QUESTION_CARD']==['changeNumberOfCardsInReward']
    q=methods['relics.QuestionCard']['changeNumberOfCardsInReward(I)I'];b=methods['relics.BustedCrown']['changeNumberOfCardsInReward(I)I']
    assert 'ICONST_1' in str(q) and 'IADD' in str(q) and 'ICONST_2' in str(b) and 'ISUB' in str(b)
    return dict(jar=RETAIL,inspected_hooks=HOOKS,active=records,question=q,crown=b,
                original_cards=[x for x in methods['dungeons.AbstractDungeon']['getRewardCards()Ljava/util/ArrayList;'] if any(t in x for t in ('changeNumberOfCardsInReward','onPreviewObtainCard','PrismaticShard'))])
if __name__=='__main__':
    r=run();write(HERE/'ORIGINAL.json',r);print(len(r['active']))
