from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.sa_calibration_round6.reference import sha,read,write
from ..price_rules import session as catalog
HERE=Path(__file__).parent
def collect():
    assert sha(JAR)==RETAIL
    items=catalog.PERMISSIONS['items'];sources={k:'relics.'+v['cls'] for k,v in items.items()}
    classes=dump(tuple(sources.values()))
    unchanged={}
    for key,cl in sources.items():
        body=classes[cl];ctor=body.get('<init>()V',[])
        if key in ('THE_COURIER','SMILING_MASK','MEMBERSHIP_CARD') or not any('AbstractRelic.<init>' in l for l in ctor):continue
        if not any('.counter:I' in l and 'PUTFIELD' in l for l in ctor) and not any(k.startswith(('onEquip(','onPreviewObtainCard(','obtain(','instantObtain(')) for k in body):
            unchanged[key]=items[key]['wire']
    names=('TINY_CHEST','MATRYOSHKA','GIRYA','DU_VU_DOLL','TOXIC_EGG','FROZEN_EGG','MOLTEN_EGG','CERAMIC_FISH')
    receipts={n:{k:v for k,v in classes[sources[n]].items() if k in ('<init>()V','onEquip()V','onObtainCard(Lcom/megacrit/cardcrawl/cards/AbstractCard;)V','onMasterDeckChange()V')} for n in names}
    assert any('CardType.CURSE' in l for l in receipts['DU_VU_DOLL']['onEquip()V'])
    for n,method,op in (('TINY_CHEST','onEquip()V','ICONST_0'),('GIRYA','<init>()V','ICONST_0'),('MATRYOSHKA','<init>()V','ICONST_2')):
        body=receipts[n][method];assert any('PUTFIELD' in l and '.counter:I' in l and op in body[i-1] for i,l in enumerate(body))
    return dict(jar=RETAIL,ordinary=unchanged,receipts=receipts)
if __name__=='__main__':write(HERE/'ORIGINAL.json',collect())
