"""Execute the original game transform on every physical choice, including blocked curse draws."""
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import dump
from ...grids.original import transformations,JAR
from ...shop_range.followup.effects import Sequence
from .survey import HERE,IDS,campaign
from .session import POOLS

def run():
    inputs=[];details=[]
    for idx in IDS:
        s=campaign.read(HERE/'samples'/f'{idx}.json')
        if s['task']!=1:continue
        for j,(cid,u,pos) in enumerate(s['rows']):
            face=s['deck'][pos][0]
            kind=next((key for key,pool in POOLS.items() if face in pool),'green')
            xs=[x for x in POOLS[kind] if x!=face]
            r=Sequence(s['rng']);expected=xs[r.integer(len(xs))]
            a,b,c=s['rng']
            inputs.append(dict(seed=s['seed'],floor=int(s['area'][0]),rng=[c,a,b],chosen=face,color=kind))
            details.append(dict(index=idx,row=j,position=pos,source=face,expected=expected,rng=r.state()))
    draws=transformations(inputs)
    assert len(draws)==len(details)
    for d,pred in zip(details,draws,strict=True):
        assert d['expected']==pred,(d,pred);d['native_draw']=pred
    methods={'events.shrines.PurificationShrine':{'update','buttonEffect'},'events.exordium.GoldenWing':{'update','buttonEffect'},
             'events.exordium.LivingWall':{'update','buttonEffect'},'cards.CardGroup':{'removeCard','getGroupWithoutBottledCards','getPurgeableCards','getUpgradableCards'},
             'relics.Omamori':{'use'},'relics.DuVuDoll':{'onMasterDeckChange'},'relics.ToxicEgg2':{'onObtainCard'},'relics.MoltenEgg2':{'onObtainCard'},
             'relics.TungstenRod':{'onLoseHpLast'},'relics.LizardTail':{'onTrigger'}}
    extracts={}
    for name,blocks in dump(tuple(methods)).items():
        for key,lines in blocks.items():
            if key.split('(')[0] in methods[name]:
                extracts[name+'#'+key]=dict(digest=sha256('\n'.join(lines).encode()).hexdigest(),calls=[line for line in lines if
                  any(v in line for v in ('getGroupWithoutBottledCards','getPurgeableCards','getUpgradableCards','removeCard','gridSelectScreen','AbstractCard.upgrade','transformCard','getTransformedCard','onMasterDeckChange','AbstractPlayer.damage','AbstractDungeon.miscRng'))])
    campaign.write(HERE/'ORIGINAL_RULES.json',dict(retail=campaign.sha(JAR),draws=details,methods=extracts))
    print(len(details),'retail physical draws',len(extracts),'methods',flush=True)

if __name__=='__main__':run()
