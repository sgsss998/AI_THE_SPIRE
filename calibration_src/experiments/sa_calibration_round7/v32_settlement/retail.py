"""Enumerate original treasure pickups with a base equip method and a literal initial counter."""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
import re
from experiments.common_relic193.pools import core_pools
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from experiments.sa_calibration_round6.reference import sha,write
HERE=Path(__file__).resolve().parent
def generate():
    assert sha(JAR)==RETAIL
    with ZipFile(JAR) as jar:
        native={Path(p).stem.lower():Path(p).stem for p in jar.namelist() if p.startswith('com/megacrit/cardcrawl/relics/') and p.endswith('.class') and '$' not in p}
    keys,_=core_pools()
    names={key:native[stem] for key,actual in keys.items() if (stem:=('SneckoSkull' if key=='SNECKO_SKULL' else actual.replace(' ','')).lower()) in native}
    methods=dump(tuple('relics.'+n for n in names.values())+('relics.AbstractRelic','potions.FairyPotion','characters.AbstractPlayer','events.exordium.ShiningLight'))
    base=methods['relics.AbstractRelic'];assert base['onEquip()V']==['0: RETURN']
    for k in ('obtain()V','instantObtain()V'):
        assert 'onEquip()V' in '\n'.join(base[k]) or k=='obtain()V'
    rows={}
    for key,n in names.items():
        d=methods['relics.'+n];ctor=d.get('<init>()V',[])
        if not any('relics.AbstractRelic.<init>' in x for x in ctor) or any(k.startswith(('obtain(','instantObtain(')) for k in d):continue
        equip=d.get('onEquip()V',[])
        if equip and equip!=['0: RETURN']:
            if key not in ('FROZEN_EGG','MOLTEN_EGG','TOXIC_EGG'):continue
            assert 'RewardItem.cards:' in str(equip) and 'onPreviewObtainCard' in str(equip)
        changes=[i for i,line in enumerate(ctor) if 'PUTFIELD' in line and '.counter:I' in line]
        if not changes:counter=0
        elif len(changes)==1:
            i=changes[0];literal=ctor[i-1].split(': ',1)[1]
            bit=re.fullmatch('ICONST_(M1|[0-5])|(?:BIPUSH|SIPUSH) (-?[0-9]+)',literal)
            if i<2 or not bit or not ctor[i-2].endswith('ALOAD_0'):continue
            if any('GOTO' in line or 'IF' in line for line in ctor[:i]):continue
            raw=bit.group(1) or bit.group(2);counter=(int(raw) if raw!='M1' else -1)+1
        else:continue
        rows[key]=dict(name=n,encoded_counter=counter,ctor=sha256('\n'.join(ctor).encode()).hexdigest())
    assert rows['OMAMORI']['encoded_counter']==3
    assert all(rows[k]['encoded_counter']==0 for k in ('BLOOD_VIAL','PRESERVED_INSECT','FROZEN_EGG'))
    fairy=methods['potions.FairyPotion'];use=fairy['use(Lcom/megacrit/cardcrawl/core/AbstractCreature;)V'];potency=fairy['getPotency(I)I']
    dmg=methods['characters.AbstractPlayer']['damage(Lcom/megacrit/cardcrawl/cards/DamageInfo;)V']
    assert potency==['0: BIPUSH 30','2: IRETURN'] and all(s in str(use) for s in ('maxHealth','FMUL','F2I','heal','destroyPotion'))
    assert all(x in str(dmg) for x in ('FairyPotion','Mark of the Bloom','AbstractPotion.use','currentHealth'))
    sun=methods['events.exordium.ShiningLight']
    return dict(original_sha=RETAIL,drops=rows,fairy=dict(potency=potency,use=use,player=[x for x in dmg if any(t in x for t in ('FairyPotion','Mark of the Bloom','Lizard Tail','AbstractPotion.use'))]),shining={k:[x for x in ls if any(t in x for t in ('damage','Collections.shuffle','upgrade','miscRng','HP_LOSS'))] for k,ls in sun.items() if k in ('buttonEffect(I)V','upgradeCards()V')})
if __name__=='__main__':
    result=generate();write(HERE/'ORIGINAL.json',result);print(len(result['drops']))
