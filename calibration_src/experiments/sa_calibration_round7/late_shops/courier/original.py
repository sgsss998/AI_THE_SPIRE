from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.neow_transform_two193.random_audit import load_pools
from experiments.sa_calibration_round6.reference import sha,read,write,ROOT
from ..typed_gifts.original import original_types

HERE=Path(__file__).parent
def run():
    java=JAR.parent/'jre/bin/java';compiler,=[r for r in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert sha(JAR)==RETAIL and sha(Path(compiler['path']))==compiler['sha256']
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    with TemporaryDirectory() as tmp:
        tmp=Path(tmp);boot=tmp/'HeadlessBoot.java'
        extra=('cards.AbstractCard','cards.CardGroup','cards.green.Strike_Green','core.Settings','helpers.CardLibrary','helpers.ModHelper','map.MapRoomNode','rooms.ShopRoom',
               'shop.Merchant','core.OverlayMenu','ui.buttons.DynamicBanner','ui.buttons.CancelButton','ui.buttons.ProceedButton','screens.CombatRewardScreen','unlock.UnlockTracker','relics.PandorasBox','relics.Courier')
        boot.write_text((ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace('"characters.AbstractPlayer"',','.join('"'+s+'"' for s in extra)+',"characters.AbstractPlayer"'))
        cards,_=load_pools();types=original_types();pool=tmp/'pool';pool.write_text(''.join(f'{k}\t{n}\t{types[n]}\n' for k in ('common','uncommon','rare') for n in cards[k]))
        def execute(args):
            o=subprocess.run(args,capture_output=True,text=True,cwd=tmp)
            if o.returncode:raise RuntimeError(o.stderr[-1400:]+o.stdout[-200:])
            return o.stdout
        execute([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',tmp,boot,HERE.parents[1]/'neow/RetailBox.java',HERE.parent/'typed_gifts/RetailTypedGifts.java',HERE/'RetailRestock.java'])
        execute([java,'-cp',f'{tmp}:{cp}','HeadlessBoot',JAR,tmp/'boot'])
        table=[s.split('\t')[1:] for s in execute([java,'-Djava.awt.headless=true','-cp',f"{tmp/'boot'}:{tmp}:{cp}",'RetailRestock',pool]).splitlines() if s.startswith('DRAW\t')]
    assert len(table)==8 and len({r[3] for r in table})>=2 and len({(r[0],*r[4:]) for r in table})==1
    ds=dump(('shop.ShopScreen','cards.CardGroup','dungeons.AbstractDungeon'))
    purchase=next(v for k,v in ds['shop.ShopScreen'].items() if k.startswith('purchaseCard('))
    calls=[purchase[i-2:i+1] for i,x in enumerate(purchase) if 'getCardFromPool' in x];assert calls and all('ICONST_0' in p[-2] for p in calls)
    get=ds['cards.CardGroup']['getRandomCard(Lcom/megacrit/cardcrawl/cards/AbstractCard$CardType;Z)Lcom/megacrit/cardcrawl/cards/AbstractCard;']
    assert any('MathUtils.random(I)I' in l for l in get)
    write(HERE/'GLOBAL_RANDOM.json',dict(retail=RETAIL,seed_as_run_parameter=table[0][0],role='Original-code targeted experiment. Reset the game seed, seeded card and merchant RNGs, rarity modifier, shop room and card pool identically before each draw. Vary only the process-wide libGDX RNG before the exact colored Courier replacement selection call. Full GUI runs were not used.',rows=[dict(global_seed=int(r[1]),rarity=r[2],restock=r[3],card_calls=int(r[4]),card_state=r[5:7],merchant_calls=int(r[7])) for r in table],purchase_calls=calls,card_group=get))

if __name__=='__main__':run()
