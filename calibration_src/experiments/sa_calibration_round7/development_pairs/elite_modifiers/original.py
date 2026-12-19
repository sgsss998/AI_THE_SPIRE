"""Put each actual problem inventory into the retail reward room and choose real buttons."""
import json
from pathlib import Path
from ... import campaign,complete_shop_return_and_city as model
from ...event_results.session import TYPES
from ...shop_range.followup import effects
from ..discovery_mechanics import live,survey
from ..v77.failures import HERE as FAILURES
HERE=Path(__file__).resolve().parent
JAVA={'CURSED_KEY':'CursedKey','NLOTHS_HUNGRY_FACE':'NlothsMask','RING_OF_THE_SNAKE':'SnakeRing','NEOWS_LAMENT':'NeowsLament',
      'TINY_HOUSE':'TinyHouse','RUNIC_PYRAMID':'RunicPyramid','PHILOSOPHERS_STONE':'PhilosopherStone','BRONZE_SCALES':'BronzeScales',
      'QUESTION_CARD':'QuestionCard','TOXIC_EGG':'ToxicEgg2','MOLTEN_EGG':'MoltenEgg2','SINGING_BOWL':'SingingBowl'}
def run(i):
    r=campaign.read(FAILURES/f'{i}.json');b=r['before'];j=r['job'];rows=b['rows'];rng=j['process_rng']
    e=model.make_engine(process_words=rng['initial_words'],purchase_sound=rng['shop_pitch'])
    ids=e._source._backend.CARD_IDS
    potions={x['wire']:x['id'] for x in effects.POOL}
    reverse={v:k for k,v in survey.POT.items()}
    cards=[(ids[int(x[1])-1],int(x[2])) for x in rows if x[0]==1]
    wire=next(int(x[1]) for x in rows if x[0]==2);drop=survey.REL[wire]
    cfg=dict(seed=str(j['seed']),stats=b['resources'],deck=[[ids[int(c)-1],int(u)] for c,u in b['deck']],
             held=[[JAVA[k],int(v)] for k,v in b['relics']],keys=b['keys'],
             belt=[potions[reverse[x]] if x else None for x in b['belt']],green=any(x[0]==5 for x in rows),drop=JAVA[drop],
             potion=next((potions[int(x[1])] for x in rows if x[0]==3),None),cards=cards)
    if drop=='SINGING_BOWL':goal='bowl'
    else:
        kind={'TOXIC_EGG':'SKILL','MOLTEN_EGG':'ATTACK'}[drop]
        pos=next(k for k,x in enumerate(row for row in rows if row[0]==1) if TYPES[str(int(x[1])-1)]==kind)
        goal='@'+str(pos)
    def prepare(root,display):
        (root/'start').write_text(json.dumps(cfg))
        (root/'plan').write_text(json.dumps(dict(display=display,choices=['relic','card',goal],floor=b['floor'])))
        return ['-Dspire.r7.inventory='+str(root/'start')]
    result=live.run(j['seed'],'elite-'+str(i),[HERE/'FixtureInventory.java'],HERE/'peer.py',prepare)
    result.update(source_job=j,initial=cfg)
    campaign.write(HERE/f'RETAIL_{i}.json',result)
    print(i,drop,[(x['options'],x['cards']) for x in result['rows'] if x['screen']=='CARD_REWARD'],result['rows'][-1]['hp'],flush=True)
if __name__=='__main__':
    import sys
    for n in sys.argv[1:]:run(int(n))
