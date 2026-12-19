"""Check the original event callbacks and preserve method digests and the operations selected from the installed retail jar."""
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from . import source
CASES={'events.exordium.BigFish':('buttonEffect',),'events.exordium.GoopPuddle':('buttonEffect',),
       'dungeons.AbstractDungeon':('returnRandomRelicTier','returnRandomScreenlessRelic','returnRandomRelicKey'),
       'relics.CeramicFish':('onObtainCard',),'relics.Matryoshka':('<init>',),'relics.Sundial':('onEquip',),
       'relics.WarPaint':('onEquip',),'relics.MoltenEgg2':('onObtainCard',),'relics.TungstenRod':('onLoseHpLast',),'characters.AbstractPlayer':('gainGold','damage')}
FIND=('Regret.','ShowCardAndObtainEffect.','spawnRelicAndObtain','returnRandom','relicRng','miscRng','RelicPool','gainGold','damage','DamageInfo','HP_LOSS','onEquip',
      'Collections.shuffle','upgrade','CardType.','canUpgrade','masterDeck','counter:I','randomLong','Random.random','BIPUSH','GoldBlockedEffect','remove(','Ectoplasm','onLoseHpLast','ISUB','ICONST_1')
def run():
    assert source.files.sha(JAR)==RETAIL
    methods=dump(tuple(CASES));out={}
    for n,names in CASES.items():
        for k,code in methods[n].items():
            if k.split('(')[0] not in names:continue
            out[n+'#'+k]=dict(sha256=sha256('\n'.join(code).encode()).hexdigest(),operations=[line for line in code if any(symbol in line for symbol in FIND)])
    def lines(prefix):return '\n'.join(line for k,v in out.items() if k.startswith(prefix) for line in v['operations'])
    fish=lines('events.exordium.BigFish#buttonEffect');goop=lines('events.exordium.GoopPuddle#buttonEffect')
    assert all(k in fish for k in ('Regret.','ShowCardAndObtainEffect.','returnRandomRelicTier','returnRandomScreenlessRelic','spawnRelicAndObtain'))
    assert all(k in goop for k in ('DamageInfo.<init>','AbstractPlayer.damage','AbstractPlayer.gainGold'))
    assert all(k in lines('relics.WarPaint#onEquip') for k in ('Collections.shuffle','randomLong','upgrade'))
    assert 'gainGold' in lines('relics.CeramicFish#onObtainCard') and 'relicRng' in lines('dungeons.AbstractDungeon#returnRandomRelicTier')
    assert 'onLoseHpLast' in lines('characters.AbstractPlayer#damage') and 'ISUB' in lines('relics.TungstenRod#onLoseHpLast') and 'Ectoplasm' in lines('characters.AbstractPlayer#gainGold')
    source.files.write(source.HERE/'OBSERVED_METHODS.json',dict(retail=RETAIL,methods=out))
    print('verified',len(out),'retail methods',flush=True)
if __name__=='__main__':run()
