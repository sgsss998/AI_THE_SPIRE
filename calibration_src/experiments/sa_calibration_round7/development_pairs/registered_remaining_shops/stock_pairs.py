"""Check both merchant prices, all nine physical cards, and the game's presentation RNG with two altered decks."""
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from dataclasses import replace
import gzip,json
from ..registered_shop_acquisitions.cauldron_pairs import assets
from ..registered_shop_acquisitions import gift_purchase
from ..registered_shop_frontiers import sales_audit
from . import source,stock_candidate,stock

def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def one(branch):
    h=source.HERE;before=h/'POSITION_8735.json';case=source.source.files.read(before)
    logfile=h/f'ORIGINAL_8735_{branch}.json.gz';doc=read(logfile);rows=doc['rows']
    assert doc['source']==sales_audit.RETAIL and doc['position']==source.source.files.sha(before)
    ed=stock_candidate.wrap(source.edition);e,s,f=source.source.replay(ed,case['job'],case['prefix'])
    p=rows[1];assets(e,f,p);sales_audit.commands(p)
    assert f.page=='SHOP_SCREEN' and f.supported_actions==f.policy_mask and not f.action_gaps
    assert tuple(i for i,b in enumerate(f.supported_actions) if b)==tuple(sorted(stock.instant.store.rights(e._inner._parent.state.vector,stock.instant.store.shop_rows(e._inner._parent.state.vector))))
    flower=branch=='flower';slot=7 if flower else 8;aid=118 if flower else 119;name='Happy Flower' if flower else 'Bottled Flame'
    shelf=deepcopy(p['shop']);product=shelf['relics'].pop(slot-7)
    assert product['id']==name and p['choices'][int(p['cmd'].split()[1])]==product['name'].lower()
    assert product['price']==(162 if flower else 264) and e._inner._commands[aid][:2]==(stock.BUY,slot)
    old=f;f=source.source.step(s,f,aid);assert not ed.checks.audit_frame(f) and not ed.checks.audit_transition(old,aid,f)
    result=rows[2];assets(e,f,result)
    assert p['gold']==385 and f.state.vector[2]==385-product['price']
    assert result['relics']==p['relics']+[[name,0 if flower else -1]]
    assert not result['physical']['bank_active'] and not p['physical']['bank_active']
    orig=p['physical'];now=result['physical']
    for k in ('card','merchant','potion','relic','bias'):assert orig[k]==now[k]
    assert p['deck']==result['deck']
    detail={}
    if not flower:
        assert f.page==stock.bottle.PAGE and not f.action_gaps and f.policy_mask==f.supported_actions
        assert {i for i,x in enumerate(f.supported_actions) if x}==set(range(110,119))
        eligible=result['shop']['cards'];uuids={z[2]:j for j,z in enumerate(result['deck'])}
        targets=[uuids[z['uuid']] for z in eligible]
        assert len(targets)==9 and targets==sorted(set(targets),reverse=True) and all(z['type']=='ATTACK' for z in eligible)
        assert [e._inner._commands[110+i][1] for i in range(9)]==targets
        chosen=int(branch);assert result['cmd']=='choose '+str(chosen)
        card=eligible[chosen];old=f;f=source.source.step(s,f,110+chosen)
        assert not ed.checks.audit_frame(f) and not ed.checks.audit_transition(old,110+chosen,f)
        result=rows[3];assets(e,f,result)
        assert result['deck']==p['deck'] and result['physical']['bottled_attacks']==[card['uuid']]
        assert f.state.vector[3114:3118]==(2,targets[chosen]+1,0,0) and [j for j,v in enumerate(stock.bottle.observer().deck(e._source._env)) if v[3]]==[targets[chosen]]
        detail=dict(card=card['id'],upgrade=card['upgrades'],uuid=card['uuid'],position=targets[chosen])
    assert f.page=='SHOP_SCREEN' and result['shop']==shelf
    return dict(branch=branch,input=source.source.files.sha(logfile),paid=product['price'],remaining=int(f.state.vector[2]),signature=ed.interface_signature().state_sha256,**detail)

def random_checks():
    probes=[];h=source.HERE
    for path in sorted(h.glob('STORE_PROCESS_8735_*.json.gz')):
        d=read(path);w=d['streams'];assert d['source']==sales_audit.RETAIL and w['gold_after']==385-w['price']
        change=next((c for c in ('Strike_G','Defend_G') if 'without_'+c in path.name),None)
        anchor=h/(f'POSITION_CONTROL_{change}.json' if change else 'POSITION_8735.json')
        assert d['position']==source.source.files.sha(anchor)
        if change:assert source.source.files.read(anchor)['controlled_change']=={'origin':source.source.files.sha(h/'POSITION_8735.json'),'removed_one_card':change}
        draw=0 if w['price']==162 else len(d['rows'][2]['shop']['cards'])
        assert draw==(0 if w['price']==162 else 8 if change=='Strike_G' else 9)
        expected=gift_purchase.presentation(tuple(map(int,w['before'])),w['pitch'],draw)
        assert expected[:2]==tuple(map(int,w['after'])) and expected[2]==4+draw+w['pitch'] and w['misc_before']==w['misc_after']
        probes.append(dict(input=source.source.files.sha(path),cards=draw,random_calls=expected[2],pitch=w['pitch'],removed=change))
    assert len(probes)==6
    return probes
if __name__=='__main__':
    rng=random_checks()
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(one,['flower',*map(str,range(9))]))
    assert len({z['position'] for z in rows[1:] if z['card']=='Strike_G'})==5
    assert {z['upgrade'] for z in rows[1:] if z['card']=='Dagger Throw'}=={0,1}
    source.source.files.write(source.HERE/'STOCK_PUBLIC.json',dict(choices=rows,random_controls=rng))
    print(len(rows),'real purchases and selections,',len(rng),'random-stream controls',flush=True)
