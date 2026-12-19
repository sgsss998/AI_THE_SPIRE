"""Compare four paid Cauldrons to the original, including the two different exits."""
import gzip
import json
from . import cauldron, cauldron_candidate, inspect
from ..registered_rooms_and_boss_gifts import edition as parent
from ..registered_random12_boundaries.session import LEAVE
from ..registered_shop_frontiers import source, sales_audit
from ..elite_modifiers.verify import NATIVE_IDS
from ...ordinary_pairs.reward_inventory.map_return import session as navigation

HERE=cauldron.instant.HERE
CASES={4522:2,2299:0,4925:0,9929:3}
def native(name,index):
    with gzip.open(HERE/name,'rt') as handle:
        run=json.load(handle)
    assert run['source']==sales_audit.RETAIL and run['status']=='settled'
    assert run['position']==source.files.sha(source.HERE/f'POSITION_{index}.json')
    return run

def canon(s):
    return ''.join(c for c in s.lower() if c.isalnum())

def assets(engine,frame,raw):
    v=frame.state.vector; backend=engine._source._backend
    assert list(v[:3])==[raw[k] for k in ('hp','max_hp','gold')]
    assert [[canon(backend.CARD_IDS[k-1]),u] for k,u in cauldron.store.stock.deck(v)]==[[canon(c),u] for c,u,_ in raw['deck']]
    assert [(canon(NATIVE_IDS.get(source.store.REL[k],backend.RELIC_NAMES[k-1])),n) for k,n in cauldron.store.stock.relics(v)]==[(canon(k),max(0,n+1)) for k,n in raw['relics']]
    actual=[source.store.POTIONS.get(int(k),'Potion Slot') for k in v[17:17+int(v[16])]]
    assert actual==[x[0] for x in raw['belt']],(actual,raw['belt'])
    assert cauldron.instant.payment.bank(engine._source._env)==raw['physical']['bank_active']

def bottles(engine,frame,raw):
    assets(engine,frame,raw)
    ids=[int(frame.state.vector[k+1]) for k in range(322,706,6) if frame.state.vector[k]==3 and not frame.state.vector[k+4]]
    assert [source.store.POTIONS[k] for k in ids]==[b['potion']['id'] for b in raw['shop']['rewards']]
    assert raw['choices']==['potion']*len(ids)
    expect={171,176}|set(range(110,110+len(ids)))
    for j,(_,can_use,can_discard) in enumerate(raw['belt']):
        if can_use:expect.add(70+j)
        if can_discard:expect.add(105+j)
    assert frame.page=='COMBAT_REWARD' and not frame.action_gaps and frame.policy_mask==frame.supported_actions
    assert expect=={i for i,x in enumerate(frame.supported_actions) if x},(expect,frame.supported_actions)
    return ids

def purchase(ed,i):
    case=source.files.read(source.HERE/f'CASE_{i:04}.json')
    e,ss,f=source.replay(ed,case['job'],[])
    acknowledgements=[]
    for j,aid in enumerate(case['prefix']):
        if f.page==LEAVE:
            assert [a for a,b in enumerate(f.supported_actions) if b]==[110]
            env=e._source._env
            old=inspect.read(env,e._source._backend);t=f.engine_steps
            f=source.step(ss,f,110)
            assert f.engine_steps==t and inspect.read(env,e._source._backend)==old
            acknowledgements.append(j)
        f=source.step(ss,f,aid)
    aid=case['missing_physical_offers'][0]['public']
    assert f.page=='SHOP_SCREEN' and aid not in case['after']['mask'] and f.supported_actions[aid] and not f.action_gaps,(i,f.page,aid,f.action_gaps)
    return e,ss,f,aid,acknowledgements

def paired(ed,i):
    fname=f'CLAIM_{i}_{CASES[i]}_0.json.gz'
    doc=native(fname,i)
    before,offer,outcome=doc['rows'][1:]
    sales_audit.commands(before)
    e,ss,f,aid,ack=purchase(ed,i);assets(e,f,before)
    f=source.step(ss,f,aid)
    initial=bottles(e,f,offer)
    receipt=e._courier_reward_process.record['cauldron_purchases'][-1]
    assert receipt['potions']==initial and receipt['paid']==before['gold']-offer['gold']
    route=native(f'BRANCH_{i}_-1.json.gz',i)['rows']
    assert [(r['page'],r.get('cmd')) for r in route[2:4]]==[('COMBAT_REWARD','proceed'),('MAP','return')]
    assert len(route)==5 and route[4]['label']=='back_to_rewards' and route[4]['page']=='COMBAT_REWARD' and route[4]['shop']['rewards']==route[2]['shop']['rewards']
    f=source.step(ss,f,171)
    assert f.state.vector[6]==5 and f.supported_actions[176] and navigation.vector(e)==(1,*initial)
    assets(e,f,route[3])
    f=source.step(ss,f,176);assert bottles(e,f,route[4])==initial
    f=source.step(ss,f,110+CASES[i]);remaining=bottles(e,f,outcome)
    assert remaining==initial[:CASES[i]]+initial[CASES[i]+1:]
    result=dict(index=i,original=source.files.sha(HERE/fname),map=source.files.sha(HERE/f'BRANCH_{i}_-1.json.gz'),
                old_prefix_acknowledgements=ack,action=aid,paid=receipt['paid'],bottles=initial,remaining=remaining,
                selected=CASES[i],belt_after=[r[0] for r in outcome['belt']])
    if i==4522:
        second=native('VISIBLE_RETURN_4522.json.gz',i)['rows']
        e,ss,f,aid,_=purchase(ed,i)
        f=source.step(ss,f,aid);bottles(e,f,second[2])
        f=source.step(ss,f,176);assert f.page=='SHOP_ROOM';assets(e,f,second[3])
        f=source.step(ss,f,110);assert f.page=='SHOP_SCREEN';assets(e,f,second[4])
        product=second[4]['choices'][int(second[4]['cmd'].split()[1])]
        found=next(j for j,x in enumerate(second[4]['shop']['cards']) if x['name'].lower()==product)
        offers=source.store.observe(e,f)['offers']
        target=next(x for x in offers if x['kind']==1 and x['slot']==found)
        assert target['visible'] and target['enabled'] and canon(target['name'])==canon(second[4]['shop']['cards'][found]['id'])
        f=source.step(ss,f,target['public']);assets(e,f,second[5])
        result['second_purchase']={'card':product,'paid':second[4]['gold']-second[5]['gold'],'action':target['public'],'original':source.files.sha(HERE/'VISIBLE_RETURN_4522.json.gz')}
    return result

def run():
    ed=cauldron_candidate.wrap(parent);rows=[]
    for i in CASES:
        row=paired(ed,i);rows.append(row);print(row,flush=True)
    source.files.write(HERE/'CAULDRON_PAIRS.json',dict(signature=ed.interface_signature().state_sha256,rows=rows))

if __name__=='__main__':run()
