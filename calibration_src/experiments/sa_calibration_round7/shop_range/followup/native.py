from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess,re
from zipfile import ZipFile
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.sa_calibration_round6.reference import ROOT,read,write,sha
from silent_env.observation import schema
from .development import HERE

def regenerate():
    fruits=('potions.EntropicBrew','potions.AbstractPotion','helpers.PotionHelper','dungeons.AbstractDungeon','relics.WarPaint',
            'relics.PrismaticShard','relics.Orrery','screens.select.GridCardSelectScreen','shop.ShopScreen')
    methods=dump(fruits)
    compiler,=[row for row in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in row['path']]
    assert sha(Path(compiler['path']))==compiler['sha256'] and sha(JAR)==RETAIL
    with ZipFile(JAR) as z:
        classes=[p.split('cardcrawl/')[1][:-6].replace('/','.') for p in z.namelist() if p.startswith('com/megacrit/cardcrawl/potions/') and p.endswith('.class') and '$' not in p]
    defs=dump(tuple(classes))
    named={}
    for cls,body in defs.items():
        ctor=body.get('<init>()V',[])
        ls=[l.split(' LDC ',1)[1] for l in ctor if ' LDC ' in l]
        rs=[l.split('PotionRarity.')[1].split(':')[0] for l in ctor if 'GETSTATIC' in l and 'PotionRarity.' in l]
        if ls and rs:named[ls[0]]=(cls,rs[0])
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}";java=JAR.parent/'jre/bin/java'
    template=(ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace('"characters.AbstractPlayer"','"helpers.PotionHelper","characters.AbstractPlayer"')
    with TemporaryDirectory() as temp:
        td=Path(temp);src=td/'HeadlessBoot.java';src.write_text(template)
        def cmd(args):
            result=subprocess.run(args,capture_output=True,text=True)
            if result.returncode:raise RuntimeError(result.stderr[-2200:])
            return result.stdout
        cmd([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',td,src,HERE/'ReadPotionPool.java'])
        cmd([java,'-cp',f'{td}:{cp}','HeadlessBoot',JAR,td/'boot'])
        ids=[l[7:] for l in cmd([java,'-Djava.awt.headless=true','-cp',f'{td}/boot:{td}:{cp}','ReadPotionPool']).splitlines() if l.startswith('POTION=')]
    norm=lambda s:re.sub('[^A-Z0-9]','',s.upper())
    enums={norm(k):v+1 for k,v in schema()['enums']['Potion'].items()}
    alias={'SteroidPotion':'FLEX_POTION','Poison Potion':'POISON_POTION','GhostInAJar':'GHOST_IN_A_JAR','FairyPotion':'FAIRY_POTION','Essence of Darkness':'ESSENCE_OF_DARKNESS','LiquidBronze':'LIQUID_BRONZE'}
    data=[]
    for n in ids:
        cls,rar=named[n];key=norm(alias.get(n,n))
        if key not in enums:raise RuntimeError((n,cls,key))
        data.append(dict(id=n,cls=cls,wire=enums[key],rarity=rar))
    assert len(data)==33
    selected={k:[l for l in ls if any(w in l for w in ('random','PotionRarity','Rng','PotionSlot','CardType.SKILL','shuffle','upgrade()','masterMaxOrbs','reward','GridCardSelectScreen','purge','loseGold','cancelUpgrade','previousScreen','setAsObtained'))]
              for n,body in methods.items() for k,ls in [(f'{n}.{m}',ll) for m,ll in body.items() if m.startswith(('use(','returnRandomPotion','getRandomPotion','onEquip(','purchasePurge(','updatePurge(','cancelUpgrade('))]}
    write(HERE/'ORIGINAL.json',dict(jar=RETAIL,ordered=data,methods=selected))
if __name__=='__main__':regenerate()
