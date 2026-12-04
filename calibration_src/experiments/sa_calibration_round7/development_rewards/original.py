"""Resolve relics by the ID passed to the original AbstractRelic constructor, including aliases."""
from pathlib import Path
from zipfile import ZipFile
import re
from experiments.common_relic193.pools import core_pools
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from experiments.sa_calibration_round6.reference import sha,write
from .survey import HERE
def capture():
    assert sha(JAR)==RETAIL
    with ZipFile(JAR) as z:
        classes=[Path(n).stem for n in z.namelist() if n.startswith('com/megacrit/cardcrawl/relics/') and n.count('/')==4 and '$' not in n and n.endswith('.class')]
    ds=dump(tuple('relics.'+n for n in classes)+('characters.AbstractPlayer','rewards.RewardItem'))
    originals={name:k for k,name in core_pools()[0].items()};identified={}
    for n in classes:
        d=ds['relics.'+n];lines=d.get('<init>()V',[])
        call=next((i for i,t in enumerate(lines) if 'relics.AbstractRelic.<init>' in t),None)
        if call is None:continue
        literal=next((t for t in lines[:call] if re.sub(r'^.*?: LDC(?:_W)? ','',t) in originals),None)
        key=originals.get(re.sub(r'^.*?: LDC(?:_W)? ','',literal or ''))
        if not key or any(x.startswith(('instantObtain(','obtain(')) for x in d) or d.get('onEquip()V',['0: RETURN'])!=['0: RETURN']:continue
        c=[i for i,l in enumerate(lines) if 'PUTFIELD' in l and '.counter:I' in l]
        if len(c)>1:continue
        value=0
        if c:
            i=c[0];m=re.fullmatch(r'.*: (?:ICONST_(M1|[0-5])|(?:BIPUSH|SIPUSH) (-?\d+))',lines[i-1])
            if i<2 or not lines[i-2].endswith('ALOAD_0') or not m or any('IF' in l or 'GOTO' in l for l in lines[:i]):continue
            x=m.group(1) or m.group(2);value=(int(x) if x!='M1' else -1)+1
        assert key not in identified
        identified[key]=dict(original=n,counter=value,ctor_id=literal)
    assert identified['WING_BOOTS']['original']=='WingBoots' and identified['WING_BOOTS']['counter']==4
    assert identified['PEN_NIB']['counter']==1
    gain=ds['characters.AbstractPlayer']['gainGold(I)V'];assert 'Ectoplasm' in gain[1] and gain[8].endswith('RETURN')
    claim=next(ls for k,ls in ds['rewards.RewardItem'].items() if k.startswith('claimReward('))
    assert 'gainGold(I)V' in str(claim)
    return dict(game=RETAIL,increment=identified,ectoplasm=gain[:9],reward_gain=[l for l in claim if 'gainGold(I)V' in l])
if __name__=='__main__':write(HERE/'RULES.json',capture())
