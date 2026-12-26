import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,ARCHIVE,dump
from experiments.sa_calibration_round6.reference import read,write,ROOT,sha
HERE=Path(__file__).parent

def run():
    compiler,=[r for r in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert sha(JAR)==RETAIL and sha(Path(compiler['path']))==compiler['sha256']
    comm=JAR.parent/'mods/CommunicationMod.jar'
    cp=':'.join(map(str,[JAR,JAR.parent/'ModTheSpire.jar',JAR.parent/'mods/BaseMod.jar',comm]))
    java=JAR.parent/'jre/bin/java'
    extras=('cards.AbstractCard','cards.CardGroup','cards.green.Strike_Green','core.Settings','potions.PotionSlot','potions.SkillPotion','potions.SteroidPotion',
            'potions.AbstractPotion','map.MapRoomNode','rooms.ShopRoom','ui.panels.TopPanel','shop.ShopScreen','shop.StorePotion','helpers.Hitbox','core.CardCrawlGame','metrics.MetricData','audio.SoundMaster')
    with TemporaryDirectory() as tmp:
        tmp=Path(tmp);boot=tmp/'HeadlessBoot.java'
        boot.write_text((ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace('"characters.AbstractPlayer"',','.join('"'+s+'"' for s in extras)+',"characters.AbstractPlayer"'))
        def exe(args):
            out=subprocess.run(args,capture_output=True,text=True,cwd=tmp)
            if out.returncode:raise RuntimeError(out.stderr[-1900:]+out.stdout[-400:])
            return out.stdout
        exe([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',tmp,boot,HERE.parents[1]/'neow/RetailBox.java',HERE/'RetailShelves.java'])
        exe([java,'-cp',f'{tmp}:{cp}','HeadlessBoot',JAR,tmp/'boot'])
        answer=exe([java,'-Djava.awt.headless=true','-cp',f"{tmp/'boot'}:{tmp}:{cp}",'RetailShelves'])
        code=exe([java,'-cp',f"{ARCHIVE/'oracle_work/tools/classes'}:{JAR.parent/'ModTheSpire.jar'}",'DumpNativeBytecode',comm,
                  'communicationmod.ChoiceScreenUtils','communicationmod.GameStateConverter'])
    kept={}
    for c in code.split('CLASS ')[1:]:
        owner,*methods=c.split('\nMETHOD ')
        for m in methods:
            k,_,b=m.partition('\n')
            if k.split('(')[0] in ('getAvailableShopItems','getShopScreenChoices','makeShopScreenChoice','getShopScreenPotions','getShopScreenState'):
                kept[owner+'.'+k]=b.splitlines()
    sale=dump(('shop.StorePotion','shop.ShopScreen'))
    bought=[list(map(int,l.split('\t')[1:])) for l in answer.splitlines() if l.startswith('BOUGHT\t')]
    excluded=[list(map(int,l.split('\t')[1:])) for l in answer.splitlines() if l.startswith('EXCLUDED\t')]
    assert len(bought)==6 and len(excluded)==2 and [r[2] for r in bought if r[3]==113]==[6,7] and [r[2] for r in bought if r[3]==60]==[2,3]
    write(HERE/'ORIGINAL.json',dict(jar=RETAIL,bridge=sha(comm),run=bought,columns=['starting_gold','original_slot','choose_index','gold_before','gold_after','belt_slot','remaining_offers'],
        unaffordable=excluded,bridge_methods=kept,methods={c:{k:v for k,v in methods.items() if k.startswith(('purchasePotion(','updatePotions('))} for c,methods in sale.items()},
        scope='Original bridge choose sets the specific bottle hitbox and original StorePotion.purchasePotion debits gold, moves the exact object to the belt and marks it sold. Harness removes that sold offer between the two calls, as ShopScreen.updatePotions does.'))

if __name__=='__main__':run()
