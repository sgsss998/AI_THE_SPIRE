"""Reconstruct the two exact original room inventories before comparing each branch."""
import json
from .source import source,HERE,campaign
from ..elite_modifiers.original import JAVA
from ... import campfire_event_and_nightmare as parent
from ..event_deck_selection import live
from ..elite_modifiers.paired_orders import POTIONS
from ...shop_range.audit import POT

CASES={
    'take0':['try-drink','card','try-drink','back','card','take0'],
    'take1':['card','take1'],'take2':['card','take2'],
    'bowl':['card','bowl','leave'],
    'discard-list':['discard','card','back','leave'],
    'discard-pack':['card','discard','bowl'],
}
def run(floor,label):
    case,game,job=source();first=next(x for x in case['partial_menus'] if x['floor']==floor)
    before=first['physical'];r=job['process_rng']
    eng=parent.make_engine(process_words=r['initial_words'],purchase_sound=r['shop_pitch']);names=eng._source._backend.CARD_IDS
    potion={name:POTIONS[k] for k,name in POT.items() if k in POTIONS}
    cfg=dict(seed=str(job['seed']),stats=list(map(int,before['resources'])),keys=list(map(int,before['keys'])),
             belt=[potion[p] if p else None for p in before['belt']],held=[[JAVA[n],v] for n,v in before['relics']],
             deck=[[names[k-1],u] for k,u in before['deck']],cards=[[names[int(row[1])-1],int(row[2])] for row in before['rows'] if row[0]==1],
             gold=next((int(row[1]) for row in before['rows'] if row[0]==4),None),choices=CASES[label])
    if floor==4 and label=='take1':cfg['choices']=['gold','card','take1']
    def setup(root,display):
        (root/'start').write_text(json.dumps(dict(display=display,**cfg)));return ['-Dspire.r7.bowl='+str(root/'start')]
    receipt=live.run(job['seed'],f'fixed-bowl-{floor}-{label}',[HERE/'FixedBowlOffer.java'],HERE/'peer.py',setup)
    receipt.update(initial=cfg,physical_packet=before['packet'],registered_prefix=first['index'])
    campaign.write(HERE/f'F{floor}_{label}.json',receipt)
    print(floor,label,len(receipt['rows']),receipt['errors'],flush=True)
if __name__=='__main__':
    import sys
    for arg in sys.argv[1:]:
        floor,label=arg.split('/');run(int(floor),label)
