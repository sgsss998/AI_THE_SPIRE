"""Find the actual drink, entered card menu, and card RNG stream in each old trajectory."""
from ... import campaign
from ..following_combat.capture import replay,step
from ..combined_hand_and_sear import edition
from ...selection_inventory.card_potions import session as potion
from ...shop_range.audit import POT
from .inspect_cases import HERE

def run():
    cases=[]
    for case in campaign.read(HERE/'CURRENT.json')['cases']:
        j=case['job'];e,s,f=replay(edition,j,[])
        k=potion.extension()
        drink=None
        for i,a in enumerate(case['prefix']):
            if 70<=a<75:
                loc=a-70
                name=POT.get(f.state.vector[17+loc])
                if name in potion.DISCOVERY:
                    drink=dict(index=i,action=a,potion=name,kind=potion.DISCOVERY[name],rng_before=list(k.rng(e._source._env)))
            f=step(s,f,a)
        if drink is None:
            cases.append(dict(index=case['index'],origin='other'));continue
        offers=[r['card_identity']['native_id'] for r in e._raw.choice_metadata['choices'] if r['kind_name']=='CARD']
        cases.append(dict(index=case['index'],job=j,source=drink,offers=offers,pre_menu=len(case['prefix']),
            rng_after=list(k.rng(e._source._env)),options=case['physical_actions']))
    campaign.write(HERE/'ORIGINS.json',dict(cases=cases))
    for r in cases:print(r['index'],r.get('source'),r.get('offers'),flush=True)
if __name__=='__main__':run()
