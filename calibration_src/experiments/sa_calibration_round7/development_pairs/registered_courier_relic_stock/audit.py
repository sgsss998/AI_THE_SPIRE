"""Check full stock, original object identities and all consequential stream changes after restocking."""
from copy import deepcopy
import json,gzip
from . import original,rules
from ..registered_shop_frontiers import sales_audit
from ..registered_shop_acquisitions.cauldron_pairs import canon
from .original import source,HERE

def one(i,slot):
    p=HERE/f'PROCESS_{i}_slot{slot}.json.gz'
    with gzip.open(p) as fd: d=json.load(fd)
    assert d['source']==sales_audit.RETAIL and d['status']=='settled' and d['position']==source.files.sha(source.HERE/f'POSITION_{i}.json')
    old,new=d['rows'][1:];s=d['streams'];before,after=s['shelf_before'],s['shelf_after']
    sales_audit.commands(old);sales_audit.commands(new)
    idx=slot-7;item=old['shop']['relics'][idx];restock=new['shop']['relics'][idx]
    assert before['id']==item['id'] and before['price']==s['price']==item['price']
    assert old['choices'][int(old['cmd'].split()[1])]==item['name'].lower()
    assert old['gold']-item['price']==new['gold']==s['gold_after'] and s['gold_before']==old['gold']
    exp=rules.draw(before,old['physical']['merchant'],'Membership Card' in dict(old['relics']))
    assert exp is not None and (exp['name'],exp['price'],exp['tier'])==(restock['id'],restock['price'],after['tier'].lower()),(i,slot,exp,restock)
    assert after['id']==exp['name'] and after['base']==rules.PRICE[exp['tier']] and after['price']==exp['price']
    assert exp['merchant']==tuple(map(int,new['physical']['merchant']))
    assert all(exp['pools'][k]==after[k] for k in rules.KEPT)
    assert new['deck']==old['deck'] and old['belt']==new['belt']
    assert new['relics'][:-1]==[[k,-2 if k=='MawBank' else v] for k,v in old['relics']]
    assert new['relics'][-1][0]==item['id']
    hp_gain=10 if item['id']=='Pear' else 0
    assert new['hp']==old['hp']+hp_gain and new['max_hp']==old['max_hp']+hp_gain
    for k in ('card','potion','relic','bias'):assert old['physical'][k]==new['physical'][k]
    shelf=deepcopy(old['shop']);shelf['relics'][idx]=restock;assert shelf==new['shop']
    assert not new['physical']['bank_active'] and s['misc_before']==s['misc_after']
    with gzip.open(HERE/f'RETAIL_{i}_slot{slot}.json.gz') as fd: natural=json.load(fd)
    a,b=natural['rows'][1:]
    # Separate JVMs generate new card UUIDs while preserving each handle within their own purchase.
    for k in ('hp','gold','max_hp','relics','belt','choices','physical'):assert b[k]==new[k],(i,k)
    assert a['deck']==b['deck'] and [c[:2] for c in b['deck']]==[c[:2] for c in new['deck']]
    return dict(index=i,slot=slot,item=item['id'],price=item['price'],next=restock['id'],next_price=restock['price'],
                skipped=exp['skipped'],after_counter=new['relics'][-1][1],hp_change=hp_gain,
                random_draws=rules.calls(s['before'],s['after']),audible=s['pitch'],
                original=source.files.sha(p),separate_game=source.files.sha(HERE/f'RETAIL_{i}_slot{slot}.json.gz'))
def run():
    rows=[one(i,j) for i,j in original.cases()]
    source.files.write(HERE/'RETAIL_AUDIT.json',dict(cases=rows))
    print([(r['item'],r['next'],r['random_draws']) for r in rows],flush=True)
if __name__=='__main__':run()
