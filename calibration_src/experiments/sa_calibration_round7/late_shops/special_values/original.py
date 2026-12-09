from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from experiments.sa_calibration_round6.reference import write,sha
from .. import session as old
HERE=Path(__file__).parent
def collect():
    assert sha(JAR)==RETAIL
    aliases={'WING_BOOTS':'WingBoots','DU_VU_DOLL':'DuVuDoll'}
    counters={'PEN_NIB':('PenNib',1),'NUNCHAKU':('Nunchaku',1)}
    health={'STRAWBERRY':('Strawberry',7),'PEAR':('Pear',10),'MANGO':('Mango',14)}
    names=set(aliases.values())|{m[0] for m in (*counters.values(),*health.values())}
    code=dump(tuple('relics.'+n for n in sorted(names)))
    for cls in aliases.values():
        assert not any(k.startswith(('onSpendGold(','onLoseGold(')) for k in code['relics.'+cls])
    for cls,x in counters.values():
        c=code['relics.'+cls];ctor=c['<init>()V']
        assert not any(k.startswith(('onEquip(','onPreviewObtainCard(')) for k in c)
        assert any('.counter:I' in ins and 'ICONST_0' in ctor[i-1] for i,ins in enumerate(ctor))
    for cls,x in health.values():
        b=code['relics.'+cls]['onEquip()V']
        assert any('BIPUSH '+str(x) in ins for ins in b) and any('increaseMaxHp' in ins for ins in b)
    return dict(jar=RETAIL,ordinary_payment=[old.stock.relic_id(k) for k in aliases],
                counters={old.stock.relic_id(k):v for k,(_,v) in counters.items()},
                health={old.stock.relic_id(k):v for k,(_,v) in health.items()},original_methods={k:v for k,v in code.items()})
if __name__=='__main__':write(HERE/'ORIGINAL.json',collect())
