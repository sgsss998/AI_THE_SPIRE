"""Independent original-game bytecode and floor-zero Java selection of physical card slots."""
from subprocess import check_output,run
from tempfile import TemporaryDirectory
from pathlib import Path
import json
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.sa_calibration_round6.reference import ROOT,sha,read,write
from . import verify,gifts
from .upgrades import shuffled

HERE=Path(__file__).resolve().parent


def main():
    assert sha(JAR)==RETAIL
    names=('events.shrines.Lab','events.shrines.WomanInBlue','events.shrines.GremlinWheelGame','relics.CallingBell',
           'relics.TinyHouse','relics.Sozu','rewards.RewardItem','characters.AbstractPlayer','relics.WarPaint',
           'relics.WingBoots','relics.IncenseBurner','relics.Girya','relics.InkBottle','relics.OldCoin',
           'relics.Matryoshka','relics.PotionBelt','relics.WhiteBeast')
    tables=dump(names)
    evidence={}
    def check(cls,method,parts):
        b=tables[cls][method]
        start=0
        hits=[]
        for token in parts:
            while token not in b[start]:
                start+=1
            hits.append(b[start]);start+=1
        evidence[cls+'#'+method]=hits
    check(names[0],'buttonEffect(I)V',['.getRandomPotion','.getRandomPotion','BIPUSH 15','.getRandomPotion','RoomPhase.COMPLETE','.CombatRewardScreen.open'])
    check(names[1],'buttonEffect(I)V',['BIPUSH 20','.loseGold','.getRandomPotion','.CombatRewardScreen.open','BIPUSH 30','.loseGold',
          '.getRandomPotion','.getRandomPotion','.CombatRewardScreen.open','BIPUSH 40','.loseGold','.getRandomPotion','.getRandomPotion',
          '.getRandomPotion','.CombatRewardScreen.open'])
    check(names[2],'applyResult()V',['.returnRandomRelicTier','.returnRandomScreenlessRelic','.addRelicToRewards','RoomPhase.COMPLETE','.CombatRewardScreen.open'])
    check(names[3],'onEquip()V',['CurseOfTheBell.<init>','.openConfirmationGrid'])
    check(names[3],'update()V',['.CombatRewardScreen.open','.ArrayList.clear','RelicTier.COMMON','.ArrayList.add','RelicTier.UNCOMMON','.ArrayList.add','RelicTier.RARE','.ArrayList.add'])
    check(names[4],'onEquip()V',['.masterDeck:','.canUpgrade','.miscRng:','.randomLong','.Collections.shuffle','.upgrade()'])
    check(names[8],'onEquip()V',['.canUpgrade','CardType.SKILL','.miscRng:','.randomLong','.Collections.shuffle','.upgrade()'])
    for i,method,n in ((9,'<init>()V',3),(10,'onEquip()V',0),(11,'<init>()V',0),(12,'<init>()V',0),(14,'<init>()V',2)):
        check(names[i],method,['ICONST_'+str(n),'.counter:I'])
    check(names[13],'onEquip()V',['SIPUSH 300','.gainGold'])
    check(names[15],'onEquip()V',['.potionSlots:I','ICONST_2','IADD','.potionSlots:I','.PotionSlot.<init>','.ArrayList.add','.PotionSlot.<init>','.ArrayList.add'])
    assert not any(k.startswith(('onEquip(','obtain(')) for k in tables[names[16]])
    cases=read(HERE/'GIFTS.json')['cases']
    args=[]
    for row in cases:
        eligible=list(range(1,13)) if row['kind']=='tiny_house' else list(range(6,12))
        a=f"{row['seed']}:"+','.join(map(str,eligible));args.append((a,row['seed'],eligible))
    compiler,=[r for r in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert sha(Path(compiler['path']))==compiler['sha256']
    java=JAR.parent/'jre/bin/java'
    with TemporaryDirectory() as tmp:
        run([java,'-jar',compiler['path'],'-1.8','-cp',JAR,'-d',tmp,HERE/'OriginalOpening.java'],check=True,capture_output=True)
        out=check_output([java,'-cp',tmp+':'+str(JAR),'OriginalOpening',*[a for a,_,_ in args]],text=True)
    parsed={k:json.loads(v) for k,v in (s.split('=') for s in out.splitlines())}
    assert all(parsed[k]==shuffled(seed,els) for k,seed,els in args)
    write(HERE/'ORIGINAL.json',dict(original_jar_sha256=RETAIL,methods=evidence,original_java_shuffle_positions=parsed))


if __name__=='__main__':
    main()
