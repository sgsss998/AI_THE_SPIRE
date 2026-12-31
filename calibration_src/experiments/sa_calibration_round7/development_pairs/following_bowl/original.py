"""Use the physical reward, exact held relics, real combat purse and independently controlled pickup order."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
from ... import campaign, returned_shop_and_card_identity as edition
from ..elite_modifiers import original as elite
from ..discovery_mechanics import live
from ..v78.retained import HERE as SOURCE
HERE=Path(__file__).resolve().parent
CASES=((315,'bowl',['card','bowl']),(315,'wallet',['gold','card']),(315,'gain',['card','first-card']),
       (3260,'juice',['potion use 0','card','bowl']),(3260,'juice-on-cards',['card','potion use 0','first-card']),
       (3260,'discard',['card','potion discard 0','bowl']))

def run(case):
    i,label,choices=case
    evidence=campaign.read(SOURCE/f'UNRESOLVED_{i}.json')
    before=evidence['after']
    job=evidence['job']
    rng=job['process_rng']
    engine=edition.make_engine(process_words=rng['initial_words'],purchase_sound=rng['shop_pitch'])
    names=engine._source._backend.CARD_IDS
    cfg=dict(seed=str(job['seed']),stats=before['resources'],keys=before['keys'],choices=choices,
             belt=[{'FRUIT_JUICE':'Fruit Juice'}[p] if p else None for p in before['belt']],
             held=[[elite.JAVA[name],counter] for name,counter in before['relics']],
             deck=[[names[int(k)-1],up] for k,up in before['deck']],
             cards=[[names[int(row[1])-1],int(row[2])] for row in before['rows'] if row[0]==1],
             gold=int(next(row[1] for row in before['rows'] if row[0]==4)))
    def prepare(root,display):
        (root/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.bowl='+str(root/'start')]
    result=live.run(job['seed'],f'ordinary-bowl-{i}-{label}',[HERE/'OrdinaryOffer.java'],HERE/'peer.py',prepare)
    result.update(source_job=job,source= result['source'],initial=cfg)
    campaign.write(HERE/f'RETAIL_{i}_{label}.json',result)
    print(i,label,[(r['screen'],r['hp'],r['max_hp'],r['gold'],r['belt']) for r in result['rows']],flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(run,CASES))
