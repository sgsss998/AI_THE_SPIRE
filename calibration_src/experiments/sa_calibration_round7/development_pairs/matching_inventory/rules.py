"""Read the retail class hierarchy and the hooks used for Match and Keep acquisitions."""
from io import BytesIO
import json
from zipfile import ZipFile
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from . import retail

HOOKS=('onPreviewObtainCard','onObtainCard','onMasterDeckChange')
EGGS={'FROZEN_EGG':'POWER','MOLTEN_EGG':'ATTACK'}
SPECIAL=('CERAMIC_FISH','DARKSTONE_PERIAPT','OMAMORI')
def parent_class(jar,qualified):
    stream=BytesIO(jar.read(qualified+'.class'))
    def u16():return int.from_bytes(stream.read(2),'big')
    if stream.read(4)!=bytes.fromhex('cafebabe'):raise ValueError(qualified)
    stream.read(4)
    pool=[None]*u16()
    idx=1
    sizes={3:4,4:4,5:8,6:8,8:2,9:4,10:4,11:4,12:4,15:3,16:2,17:4,18:4,19:2,20:2}
    while idx<len(pool):
        tag=stream.read(1)[0]
        if tag==1:pool[idx]=stream.read(u16()).decode('utf-8',errors='replace')
        elif tag==7:pool[idx]=u16()
        else:stream.read(sizes[tag])
        idx+=2 if tag in (5,6) else 1
    stream.read(4)
    return pool[pool[u16()]].replace('/','.')

def run():
    cases=[json.loads(f.read_bytes()) for f in sorted(retail.HERE.glob('CASE_*.json'))]
    names=sorted({r for c in cases for r,n in c['relics']})
    java={key:retail.lookup('relics',key) for key in [*names,*SPECIAL]}
    classes=['relics.'+n for n in java.values()]
    bytecode=dump(('events.shrines.GremlinMatchGame','vfx.cardManip.ShowCardAndObtainEffect','relics.AbstractRelic',*classes))
    with ZipFile(JAR) as jar:
        parents={n:parent_class(jar,'com/megacrit/cardcrawl/relics/'+n) for n in java.values()}
    records={}
    for key,kind in java.items():
        display='com.megacrit.cardcrawl.relics.'+kind
        assert parents[kind]=='com.megacrit.cardcrawl.relics.AbstractRelic',display
        hooks={n:next((b for method,b in bytecode['relics.'+kind].items() if method.startswith(n+'(')),None) for n in HOOKS}
        overrides={n:b for n,b in hooks.items() if b is not None}
        if key not in {*EGGS,*SPECIAL}:assert not overrides,key
        if key in EGGS:
            assert set(overrides)==set(HOOKS[:2])
            assert any('.onObtainCard(' in l for l in overrides['onPreviewObtainCard']),key
            obtained=overrides['onObtainCard']
            assert all(any(t in l for l in obtained) for t in ('CardType.'+EGGS[key],'.canUpgrade()', '.upgrade()')),key
        records[key]=dict(original_class=display,parent='AbstractRelic',overrides=overrides)
    match=bytecode['events.shrines.GremlinMatchGame'];obtain=bytecode['vfx.cardManip.ShowCardAndObtainEffect']
    assert any('onPreviewObtainCard' in l for l in next(v for k,v in match.items() if k.startswith('initializeCards')))
    assert all(any(n in l for l in obtain['update()V']) for n in HOOKS[1:])
    assert any('Omamori.use()' in l for v in obtain.values() for l in v)
    assert all(bytecode['relics.AbstractRelic'][k]==['0: RETURN'] for k in bytecode['relics.AbstractRelic'] if k.split('(')[0] in HOOKS)
    return dict(source=RETAIL,observed_relics=names,observed_belt=sorted({n for c in cases for n in c['belt'] if n}),
                inspected=records,upgrade_kinds=EGGS,excluded_effects=list(SPECIAL),case_count=len(cases))
if __name__=='__main__':
    doc=run();(retail.HERE/'BEHAVIOR.json').write_text(json.dumps(doc,indent=2)+'\n')
