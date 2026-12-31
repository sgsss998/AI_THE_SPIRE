from tempfile import TemporaryDirectory
from pathlib import Path
import subprocess
from experiments.neow_transform_two193.random_audit import load_pools
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from experiments.sa_calibration_round6.reference import read,write,ROOT,sha
from .. import survey
HERE=Path(__file__).parent
def actual(rows):
    java=JAR.parent/'jre/bin/java';compiler,=[r for r in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert sha(JAR)==RETAIL and sha(Path(compiler['path']))==compiler['sha256']
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    with TemporaryDirectory() as tmp:
        p=Path(tmp);boot=p/'boot';src=p/'HeadlessBoot.java';pool=p/'pools';cases=p/'cases'
        extra=('cards.AbstractCard','cards.CardGroup','cards.green.Strike_Green','core.Settings','helpers.CardLibrary','helpers.ModHelper','map.MapRoomNode','rooms.ShopRoom','shop.Merchant','core.OverlayMenu','ui.buttons.DynamicBanner','ui.buttons.CancelButton','ui.buttons.ProceedButton','screens.CombatRewardScreen','unlock.UnlockTracker','relics.PandorasBox')
        src.write_text((ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace('"characters.AbstractPlayer"',','.join('"'+s+'"' for s in extra)+',"characters.AbstractPlayer"'))
        cards,_=load_pools();pool.write_text(''.join(f'{k}\t{n}\n' for k in ('common','uncommon','rare') for n in cards[k]))
        cases.write_text('\n'.join('\t'.join(map(str,[*r['card_before'][:2],r['card_before'][3],5 if 'groups' in r else 1])) for r in rows))
        def run(args):
            out=subprocess.run(args,capture_output=True,text=True,cwd=p)
            if out.returncode:raise RuntimeError(out.stderr[-1200:]+out.stdout[-300:])
            return out.stdout
        run([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',p,src,HERE.parents[1]/'neow/RetailBox.java',HERE/'RetailGiftCards.java'])
        run([java,'-cp',f'{p}:{cp}','HeadlessBoot',JAR,boot])
        lines=run([java,'-Djava.awt.headless=true','-cp',f'{boot}:{p}:{cp}','RetailGiftCards',pool,cases])
    results=[];groups=[]
    for line in lines.splitlines():
        if line.startswith('GROUP\t'):groups.append(line.split('\t')[1].split(','))
        elif line.startswith('RNG\t'):results.append((groups,[int(x) for x in line.split('\t')[1:]]));groups=[]
    assert len(results)==len(rows)
    out=[]
    for r,(groups,end) in zip(rows,results,strict=True):
        before=r['card_before'];after=r['card_after'];matched=after[:2]==end[:2] and end[2]==after[2]-before[2]
        assert matched and ('groups' not in r or r['groups']==groups),(r['seed'],r['step'],groups,end,after)
        out.append(dict(seed=r['seed'],step=r['step'],groups=groups,shown='groups' in r,final_card_rng=end))
    return out
def run():
    samples=[r for name in ('CAULDRONS','ORRERIES') for r in read(HERE/(name+'.json')) if r['offered']]
    results=actual(samples)
    code=dump(('relics.Cauldron','relics.Orrery','helpers.PotionHelper','screens.CombatRewardScreen'))
    method=code['helpers.PotionHelper']['getRandomPotion()Lcom/megacrit/cardcrawl/potions/AbstractPotion;']
    assert all(any(t in l for l in method) for t in ('AbstractDungeon.potionRng','Random.random','ArrayList.get','getPotion('))
    hooks={c:code[c]['onEquip()V'] for c in ('relics.Cauldron','relics.Orrery')}
    write(HERE/'ORIGINAL.json',dict(jar=RETAIL,card_checks=results,potion_method=method,ordered_potion_pool=sha(HERE.parents[1]/'shop_range/followup/ORIGINAL.json'),open_effects=hooks))
if __name__=='__main__':run()
