from pathlib import Path
from functools import lru_cache
from tempfile import TemporaryDirectory
import subprocess
from experiments.neow_transform_two193.random_audit import load_pools
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.sa_calibration_round6.reference import ROOT,sha,read,write
from experiments.sa_calibration_round7.death_family.thief_rewards.observation.build import build
from ..shop_range import audit
from ..shop_range.followup import candidate
from ..death_family.verify import to
HERE=Path(__file__).resolve().parent
from .kernel import reader

def game():
    r=next(r for r in audit.inputs() if r['seed']==4040746387462698126)
    return to(candidate,r['seed'],r['actions'][:53])

def evidence():
    assert sha(JAR)==RETAIL
    java=JAR.parent/'jre/bin/java';compiler,=[r for r in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    e,s,f=game();env=e._source._env.clone();start=reader().random_state(env)
    assert env.step(90);post=reader().random_state(env);obs=env.observe();names=e._source._backend.CARD_IDS
    expected=[[names[int(obs[i+1])-1]+':'+str(int(obs[i+2])) for i in range(322,706,6) if obs[i]==1 and obs[i+3]==g] for g in range(5)]
    with TemporaryDirectory() as temp:
        td=Path(temp);src=td/'HeadlessBoot.java';stocks=td/'pools';cases=td/'case'
        extra=('cards.AbstractCard','cards.CardGroup','cards.green.Strike_Green','core.Settings','helpers.CardLibrary','helpers.ModHelper','map.MapRoomNode','rooms.ShopRoom','shop.Merchant','core.OverlayMenu','ui.buttons.DynamicBanner','ui.buttons.CancelButton','ui.buttons.ProceedButton','screens.CombatRewardScreen','unlock.UnlockTracker','relics.PandorasBox')
        src.write_text((ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace('"characters.AbstractPlayer"',','.join('"'+x+'"' for x in extra)+',"characters.AbstractPlayer"'))
        cards,_=load_pools();stocks.write_text(''.join(f'{k}\t{n}\n' for k in ('common','uncommon','rare') for n in cards[k]));cases.write_text('\t'.join(str(z) for z in (start[0],start[1],start[3])))
        def run(args):
            ans=subprocess.run(args,capture_output=True,text=True,cwd=td)
            if ans.returncode:raise RuntimeError(ans.stderr[-2200:]+ans.stdout[-200:])
            return ans.stdout
        run([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',td,src,HERE.parent/'neow/RetailBox.java',HERE/'RetailShopCards.java',HERE/'RetailReturn.java'])
        run([java,'-cp',f'{td}:{cp}','HeadlessBoot',JAR,td/'boot'])
        res=run([java,'-Djava.awt.headless=true','-cp',f'{td}/boot:{td}:{cp}','RetailShopCards',stocks,cases])
        back=run([java,'-Djava.awt.headless=true','-cp',f'{td}/boot:{td}:{cp}','RetailReturn']);print(back,flush=True)
    groups=[l[6:].split(',') for l in res.splitlines() if l.startswith('GROUP\t')]
    rng=next(list(map(int,l.split('\t')[1:])) for l in res.splitlines() if l.startswith('RNG\t'))
    print(groups,expected,rng,post,flush=True)
    gamecode=dump(('relics.Orrery','screens.CombatRewardScreen','rooms.ShopRoom','shop.Merchant','ui.buttons.CancelButton','dungeons.AbstractDungeon'))
    store=gamecode['relics.Orrery']['onEquip()V'];ui=gamecode['screens.CombatRewardScreen']['open(Ljava/lang/String;)V'];items=gamecode['screens.CombatRewardScreen']['setupItemReward()V']
    assert any('ICONST_4' in l for l in store) and any('addCardToRewards' in l for l in store)
    assert any('setupItemReward' in l for l in ui) and any('ProceedButton.hide' in l for l in ui) and any('CancelButton.show' in l for l in ui)
    assert any('140: NEW' in l and 'RewardItem' in l for l in items) and any('ArrayList.add' in l for l in items)
    return dict(jar=RETAIL,seed=4040746387462698126,start=start,simulator=expected,original=groups,simulator_rng=post,original_rng=rng,
        return_receipt=back.strip(),matches=groups==expected,matching_rng=rng[:2]==list(post[:2]) and rng[2]==post[2]-start[2],handle=sha(HERE/'RetailShopCards.java'),
        original_rules={n:[l for l in m if any(t in l for t in ('ICONST_4','addCardToRewards','open(','setupItemReward','ProceedButton.hide','CancelButton.show','ShopRoom.merchant','Merchant.update'))]
        for n,m in [('equip',store),('reward_screen',ui),('merchant_survives',gamecode['rooms.ShopRoom']['update()V'])]})
if __name__=='__main__':write(HERE/'ORIGINAL.json',evidence())
