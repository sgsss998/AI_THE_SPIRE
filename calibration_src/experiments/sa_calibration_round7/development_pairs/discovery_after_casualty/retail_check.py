"""Measure the original generated offers, RNG, chosen card, hand and skip for each recorded control."""
from ... import campaign
from ...selection_inventory.card_potions.retail import generate
from .inspect_cases import HERE

def run():
    origins=campaign.read(HERE/'ORIGINS.json')['cases']
    concrete=[r for r in origins if 'source' in r]
    results=generate([r['source'] for r in concrete])
    cards=[]
    for r,(offers,rng,_) in zip(concrete,results,strict=True):
        cards.append(dict(index=r['index'],cards=offers,correct_offer=offers==r['offers'],rng=rng,correct_rng=rng==r['rng_after']))
    match=next(x for x in cards if x['index']==603)
    files=[]
    for i in range(4):
        path=HERE/f'ORIGINAL_603_{i}.json'
        primary=campaign.read(path);t=primary['rows'];menu=t[2];after=t[-1]
        assert [x[0] for x in menu['offered']]==match['cards'] and menu['hp']==after['hp']==[0,33]
        assert menu['belt']==after['belt']==['Potion Slot','Potion Slot']
        assert t[0]['command']=='play 1 0' and t[1]['command']=='potion use 0'
        base={r[1] for r in menu['hand']}
        new=[c for c in after['hand'] if c[1] not in base]
        assert {r[1] for r in after['hand']}>=base
        assert not new if i==3 else len(new)==1 and new[0][0]==match['cards'][i] and new[0][2]==0
        files.append(dict(choice=i,archive=campaign.sha(path),command=menu['command'],added=[x[0] for x in new]))
    campaign.write(HERE/'RETAIL_CHECK.json',dict(generated=cards,original_controls=files,original_game=primary['source']))
    print(len(cards),sum(r['correct_offer'] for r in cards),sum(r['correct_rng'] for r in cards),files,flush=True)
if __name__=='__main__':run()
