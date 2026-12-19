"""Extract actual relic callback implementations and literal users from the pinned retail JAR."""
from functools import lru_cache
from hashlib import sha256
from zipfile import ZipFile
import json
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from experiments.reward_relic_scope.native_rules import literals
from .classify import HERE
CLASSES={'CURSED_KEY':'CursedKey','RUNIC_PYRAMID':'RunicPyramid','GREMLIN_VISAGE':'GremlinMask',
'NINJA_SCROLL':'NinjaScroll','BAG_OF_MARBLES':'BagOfMarbles','PEN_NIB':'PenNib','ANCIENT_TEA_SET':'AncientTeaSet',
'TINY_CHEST':'TinyChest','OMAMORI':'Omamori','HAPPY_FLOWER':'HappyFlower','PRESERVED_INSECT':'PreservedInsect','ANCHOR':'Anchor',
'BLOOD_VIAL':'BloodVial','COFFEE_DRIPPER':'CoffeeDripper','HOVERING_KITE':'HoveringKite','RING_OF_THE_SNAKE':'SnakeRing'}
@lru_cache
def callbacks():
    assert sha256(JAR.read_bytes()).hexdigest()==RETAIL
    classes=dump(tuple('relics.'+c for c in CLASSES.values()));out={};ids={}
    with ZipFile(JAR) as z:
        for wire,c in CLASSES.items():
            fn=classes['relics.'+c];init=fn['<init>()V'];rid=next(l[7:] for l in init if l.startswith('1: LDC '));ids[rid.encode()]=wire
            hooks=sorted(k.split('(')[0] for k in fn if k.split('(')[0] not in ('<init>','<clinit>','makeCopy','getUpdatedDescription','setDescription','updateDescription'))
            out[wire]=dict(name=c,native_id=rid,hooks=hooks,external_id_references=[],class_sha256=sha256(z.read('com/megacrit/cardcrawl/relics/'+c+'.class')).hexdigest())
        for p in z.namelist():
            if p.startswith('com/megacrit/cardcrawl/') and p.endswith('.class'):
                for rid in literals(z.read(p)).intersection(ids):
                    wire=ids[rid];short=p[len('com/megacrit/cardcrawl/'):-6]
                    if short!='relics/'+CLASSES[wire]:out[wire]['external_id_references'].append(short)
    return out
if __name__=='__main__':
    o=callbacks()
    (HERE/'RETAIL.json').write_text(json.dumps(o,indent=2)+'\n')
    for n,r in o.items():print(n,r['hooks'],r['external_id_references'])
