"""Compare the original paid item, all remaining offers, each deck occurrence and the random calls."""
from copy import deepcopy
import gzip
import json
from . import instant
from ..registered_shop_frontiers import sales_audit, source

HERE=instant.HERE
files=source.files
ITEMS={4101:'War Paint',7970:'Sundial',8735:'Membership Card'}

def check(doc,physical,index):
    assert doc['status']=='settled' and doc['source']==sales_audit.RETAIL
    assert doc['position']==files.sha(source.HERE/f'POSITION_{index}.json')
    assert len(doc['rows'])==3
    before,after=doc['rows'][1:]
    assert before['page']==after['page']=='SHOP_SCREEN'
    sales_audit.commands(before)
    sales_audit.commands(after)
    for field in ('hp','max_hp','belt'):
        assert before[field]==after[field]
    item=ITEMS[index]
    shelf=deepcopy(before['shop'])
    chosen=shelf['relics'].pop(doc['slot']-7)
    assert chosen['id']==item and before['choices'][int(before['cmd'].split()[1])]==chosen['name'].lower()
    assert before['gold']-after['gold']==chosen['price']
    if item=='Membership Card':
        shelf['purge_cost']=instant.discounts.half(shelf['purge_cost'])
        for family in ('cards','potions','relics'):
            for entry in shelf[family]:
                entry['price']=instant.discounts.half(entry['price'])
    assert shelf==after['shop']
    held=[(k,-2 if k=='MawBank' else n) for k,n in before['relics']]
    assert [tuple(x) for x in after['relics']]==held+[(item,0 if item=='Sundial' else -1)]
    assert not after['physical']['bank_active']
    assert before['physical']['bank_active']==(item=='Membership Card')
    for k in ('card','merchant','potion','relic','bias'):
        assert before['physical'][k]==after['physical'][k]
    for phase,real in [('before',before),('after',after)]:
        snap=physical[phase]
        assert real['gold']==snap['base'][2] and [c[:2] for c in real['deck']]==snap['deck']
    assert [c[2] for c in before['deck']]==[c[2] for c in after['deck']]
    upgrades=[i for i,(a,b) in enumerate(zip(before['deck'],after['deck'],strict=True)) if a!=b]
    if item=='War Paint':
        assert len(upgrades)==2 and [after['deck'][i][0] for i in upgrades]==['Defend_G','Escape Plan']
        assert all(after['deck'][i][1]==before['deck'][i][1]+1 for i in upgrades)
    else:
        assert not upgrades
    obs=doc.get('streams')
    if obs:
        assert obs['price']==chosen['price'] and (obs['gold_before'],obs['gold_after'])==(before['gold'],after['gold'])
        for phase in ('before','after'):
            count,a,b=physical[phase]['rng']['misc']
            assert tuple(map(int,obs['misc_'+phase]))==(a,b,count)
        a,b,calls=instant.presentation(tuple(map(int,obs['before'])),obs['pitch'])
        assert [a,b]==list(map(int,obs['after'])) and calls==4+obs['pitch']
    return dict(item=item,paid=chosen['price'],gold=after['gold'],upgraded_positions=upgrades,
                price_of_removal=shelf['purge_cost'],sound=obs['pitch'] if obs else None)

def run():
    rows=[]
    probes=[]
    for idx in ITEMS:
        physical=files.read(HERE/f'PHYSICAL_{idx}.json')
        paths=sorted(path for prefix in ('RETAIL','PROCESS','SILENT') for path in HERE.glob(f'{prefix}_{idx}_*.json.gz'))
        for path in paths:
            native=json.load(gzip.open(path))
            outcome=check(native,physical,idx)
            rows.append(dict(file=path.name,sha=files.sha(path),**outcome))
            if outcome['sound'] is not None:
                assert outcome['sound']==path.name.startswith('PROCESS')
            else:
                for k in ('gold','stock','deck'):
                    changed=deepcopy(native)
                    after=changed['rows'][2]
                    if k=='gold':after['gold']+=1
                    elif k=='stock':after['shop']['cards'][0]['price']+=1
                    else:after['deck'][0][2]='wrong-occurrence'
                    try:check(changed,physical,idx)
                    except AssertionError:probes.append([idx,k])
                    else:raise AssertionError(('Accepted altered purchase',idx,k))
    assert len(rows)==8 and len(probes)==9
    files.write(HERE/'INSTANT_NATIVE.json',dict(source=sales_audit.RETAIL,rows=rows,rejected=probes))

if __name__=='__main__':run()
