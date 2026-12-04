"""Verify independent native purchase/claim branches, mutable receipts, and the payment RNG."""
from copy import deepcopy
from . import cauldron_pairs as paired, gift_purchase
from ..registered_shop_frontiers import source

def check(game, paid, ids, selected):
    pre,offer,end=game['rows'][1:]
    assert game['slot']==9 and pre['page']=='SHOP_SCREEN' and offer['page']==end['page']=='COMBAT_REWARD'
    sold=pre['shop']['relics'][2]
    assert sold['id']=='Cauldron' and sold['name'].lower()==pre['choices'][int(pre['cmd'].split()[1])]
    assert paid==sold['price']==pre['gold']-offer['gold'] and end['gold']==offer['gold']
    assert offer['relics']==[[k,-2 if k=='MawBank' else v] for k,v in pre['relics']]+[['Cauldron',-1]]
    assert not offer['physical']['bank_active'] and not end['physical']['bank_active']
    for k in ('hp','max_hp','deck','belt'):
        assert offer[k]==pre[k]
    for k in ('hp','max_hp','deck','relics'):
        assert offer[k]==end[k]
    names=[source.store.POTIONS[n] for n in ids]
    original=lambda r:[x['potion']['id'] for x in r['shop']['rewards']]
    assert original(offer)==names and offer['cmd']=='choose '+str(selected)
    assert original(end)==names[:selected]+names[selected+1:]
    belt=[x[0] for x in offer['belt']]
    if 'Sozu' not in dict(offer['relics']):belt[belt.index('Potion Slot')]=names[selected]
    assert belt==[x[0] for x in end['belt']]
    assert end['physical']['potion']==offer['physical']['potion']
    before_rng=tuple(map(int,pre['physical']['potion']))
    roll,expected=paired.cauldron.typed.bottles.roll(before_rng)
    assert roll==ids and expected==tuple(map(int,offer['physical']['potion']))

def run():
    records=source.files.read(paired.HERE/'CAULDRON_PAIRS.json');negative=[];streams=[]
    for r in records['rows']:
        i=r['index'];sel=r['selected']
        name=f'CLAIM_{i}_{sel}_0.json.gz';d=paired.native(name,i)
        assert r['original']==source.files.sha(paired.HERE/name) and r['map']==source.files.sha(paired.HERE/f'BRANCH_{i}_-1.json.gz')
        check(d,r['paid'],r['bottles'],sel)
        for field in ('price','potion','occurrence','belt'):
            bad=deepcopy(d);pre,offer,end=bad['rows'][1:]
            if field=='price':pre['shop']['relics'][2]['price']+=1
            elif field=='potion':end['shop']['rewards'].reverse()
            elif field=='occurrence':end['deck'][0][2]='changed-original-object'
            else:end['belt'][0][0]='changed-potion-slot'
            try:check(bad,r['paid'],r['bottles'],sel)
            except AssertionError:negative.append((i,field))
            else:raise ValueError(('accepted altered purchase',i,field))
        for mode in ('PROCESS','SILENT'):
            for p in paired.HERE.glob(f'{mode}_{i}_*.json.gz'):
                sample=paired.native(p.name,i);obs=sample['streams'];pre,after=sample['rows'][1:]
                assert obs['price']==r['paid'] and (obs['gold_before'],obs['gold_after'])==(pre['gold'],after['gold'])
                a,b,n=gift_purchase.presentation(tuple(map(int,obs['before'])),obs['pitch'],1)
                assert (a,b)==tuple(map(int,obs['after'])) and n==5+obs['pitch']
                assert bool(obs['pitch'])==(mode=='PROCESS') and obs['misc_before']==obs['misc_after']
                streams.append(dict(index=i,file=p.name,sha=source.files.sha(p),draws=n))
    assert len(negative)==16 and sorted(r['draws'] for r in streams)==[5,6]
    source.files.write(paired.HERE/'CAULDRON_NATIVE.json',dict(checked_pairs=len(records['rows']),streams=streams,rejected_mutations=negative))
if __name__=='__main__':run()
