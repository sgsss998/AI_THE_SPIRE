from pathlib import Path
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import subprocess
from experiments.common_relic193.pools import JAR,core_pools
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from experiments.sa_calibration_round6.reference import sha,write
from ...elite_claims.session import EGGS
from ...event_rewards.session import events
from .sample import HERE,read
def run():
    assert sha(JAR)==RETAIL
    names,tiers=core_pools();regular={s for tier in tiers[:3] for s in tier};eligible=dict(events.PASSIVE)|{n:0 for n in EGGS}
    with ZipFile(JAR) as jar:
        available={Path(p).stem.lower():Path(p).stem for p in jar.namelist() if p.startswith('com/megacrit/cardcrawl/relics/') and '$' not in p and p.endswith('.class')}
    classes={}
    for key,title in names.items():
        rid=events.relic_id(key);cls=available.get(('SneckoSkull' if key=='SNECKO_SKULL' else title.replace(' ','')).lower())
        if cls and rid in eligible and title in regular:classes[rid]='relics.'+cls
    methods=dump(tuple(sorted(set(classes.values())|{'relics.AbstractRelic','events.shrines.GremlinWheelGame','dungeons.AbstractDungeon'})))
    orig=methods['relics.AbstractRelic'];assert orig['canSpawn()Z']==['0: ICONST_1','1: IRETURN'] and orig['onEquip()V']==['0: RETURN']
    reference=methods['relics.ToxicEgg2']['canSpawn()Z'];assert '9: BIPUSH 48' in reference
    allowed={}
    for rid,cls in classes.items():
        rules=methods[cls];ctor=rules.get('<init>()V',[])
        if 'onEquip()V' in rules:
            if rid not in EGGS:continue
            equip=' '.join(rules['onEquip()V'])
            assert 'CombatRewardScreen.rewards' in equip and 'RewardItem.cards' in equip and 'masterDeck' not in equip
        if not any('AbstractRelic.<init>' in op for op in ctor):continue
        if 'canSpawn()Z' not in rules:maximum=None
        elif rules['canSpawn()Z']==reference:maximum=48
        else:continue
        allowed[rid]=dict(java=cls,maximum_floor=maximum)
    assert set(EGGS)<=allowed.keys() and events.relic_id('KUNAI') in allowed
    write(HERE/'ALLOW.json',allowed)
    wheel=methods['events.shrines.GremlinWheelGame'];d=methods['dungeons.AbstractDungeon'];rule=next(v for k,v in d.items() if k.startswith('returnRandomScreenlessRelic('))
    from ...background_native.offscreen_probe import compile_sources
    natural=read(HERE/'NATURAL.json')
    with TemporaryDirectory() as t:
        root=Path(t);java,props,cp=compile_sources(root,HERE/'RetailWheelRandom.java')
        run=subprocess.run([java,*props,'-cp',cp,'RetailWheelRandom',*map(str,natural[0]['misc']),*map(str,natural[0]['relic'])],text=True,capture_output=True,check=True)
    draws=[list(map(int,line.split(','))) for line in run.stdout.splitlines() if line and line[0].isdigit()]
    assert draws==[[1,*natural[1]['misc']],[73,*natural[2]['relic']]]
    write(HERE/'ORIGINAL.json',dict(jar=RETAIL,count=len(allowed),original_random_draws=draws,spawn_rule_for_eggs=reference,original_equipment_hook=orig['onEquip()V'],default_spawn=orig['canSpawn()Z'],excluded_by_original_selector=[x.split('LDC_W ')[-1] for x in rule if 'LDC_W ' in x and 'Returning ' not in x and 'relic' not in x],
      spin=[x for x in wheel['buttonEffect(I)V'] if any(k in x for k in ('miscRng','Random.random(II)','result:I'))],reward=[x for x in wheel['applyResult()V'] if any(k in x for k in ('returnRandomRelicTier','returnRandomScreenlessRelic','addRelicToRewards','CombatRewardScreen.open'))]))
if __name__=='__main__':run()
