from tempfile import TemporaryDirectory
from pathlib import Path
import subprocess
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.sa_calibration_round6.reference import read,write,sha
from ..shop_orrery.original import ROOT
from .survey import HERE

def run():
    assert sha(JAR)==RETAIL
    before=read(HERE.parent/'elite_loot/ORIGINAL.json');assert before['jar']==RETAIL
    names=('Courier','DarkstonePeriapt','FrozenEgg2','MoltenEgg2','ToxicEgg2','HappyFlower','JuzuBracelet','DuVuDoll','Pear','Strawberry',
           'WarPaint','CeramicFish','Matryoshka','Omamori','PotionBelt','BottledLightning','InkBottle','Sundial')
    defs=dump(tuple('relics.'+n for n in names))
    rules={n:{k:[l for l in ls if any(t in l for t in ('counter:','CardType.','gainGold','increaseMaxHp','potionSlots','BIPUSH','ICONST','onMasterDeckChange','getPurgeableCards','getSkills','inBottleLightning','GridCardSelectScreen.open','canUpgrade','upgrade()','miscRng','Collections.shuffle','onPreviewObtainCard'))] for k,ls in d.items() if k.startswith(('<init>','onEquip','onMasterDeckChange','onObtainCard','onPreview','update()'))} for n,d in defs.items()}
    for n in ('DarkstonePeriapt','JuzuBracelet'):assert 'onEquip()V' not in rules['relics.'+n]
    b=rules['relics.BottledLightning'];assert 'getSkills' in str(b['onEquip()V']) and 'inBottleLightning' in str(b['update()V'])
    assert 'gainGold' in str(rules['relics.CeramicFish']) and 'BIPUSH 9' in str(rules['relics.CeramicFish'])
    java=JAR.parent/'jre/bin/java';cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    comp,=[r for r in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert sha(Path(comp['path']))==comp['sha256']
    with TemporaryDirectory() as tmp:
        td=Path(tmp);source=td/'HeadlessBoot.java'
        extra=('cards.AbstractCard','cards.CardGroup','cards.green.Strike_Green','core.Settings','relics.ToxicEgg2','relics.MoltenEgg2','relics.FrozenEgg2','screens.CombatRewardScreen')
        source.write_text((ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace('"characters.AbstractPlayer"',','.join('"'+n+'"' for n in extra)+',"characters.AbstractPlayer"'))
        def call(args):
            res=subprocess.run(args,cwd=td,text=True,capture_output=True)
            if res.returncode:raise RuntimeError(res.stderr[-1500:]+res.stdout[-200:])
            return res.stdout
        call([java,'-jar',comp['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',td,source,HERE.parent/'neow/RetailBox.java',HERE.parent/'treasure_claims/RetailEquip.java',HERE/'RetailElites.java'])
        call([java,'-cp',f'{td}:{cp}','HeadlessBoot',JAR,td/'boot'])
        out=call([java,'-Djava.awt.headless=true','-cp',f'{td}/boot:{td}:{cp}','RetailElites'])
    eggs={l.split('\t')[1]:l.split('\t')[2:] for l in out.splitlines() if l.startswith('EGG\t')}
    assert eggs=={k:[v,v] for k,v in [('FrozenEgg2','0,0,1'),('ToxicEgg2','0,1,0'),('MoltenEgg2','1,0,0')]}
    return dict(jar=RETAIL,original_elite_order=before['elite_order'],real_egg_preview_and_receipt=eggs,
                bottle_type_and_physical_instance=b,methods=rules)
if __name__=='__main__':write(HERE/'ORIGINAL.json',run())
