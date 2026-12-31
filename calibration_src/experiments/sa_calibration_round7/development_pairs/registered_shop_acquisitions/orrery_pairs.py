"""Match the ten native card bundles, two paid claims and both merchant exits."""
from . import cauldron_pairs as paired, orrery, orrery_candidate, gift_purchase
from ..registered_shop_frontiers import source,sales_audit

HERE=paired.HERE
SELECTIONS={5265:(4,0),7039:(3,1)}

def names(e,offers):
    ids=e._source._backend.CARD_IDS
    return [[[ids[k-1],u] for k,u in group] for group in offers]

def mask(f,r,selected=False):
    rights={177} if selected else {171,176}
    rights.update(110+j for j in range(len(r['choices'])))
    for i,(_,use,discard) in enumerate(r['belt']):
        if use:rights.add(70+i)
        if discard:rights.add(105+i)
    assert f.policy_mask==f.supported_actions and not f.action_gaps and rights=={i for i,b in enumerate(f.supported_actions) if b},(r['page'],rights,[i for i,b in enumerate(f.supported_actions) if b],f.action_gaps)

def reward(e,f,r):
    paired.assets(e,f,r)
    assert f.page==r['page']=='COMBAT_REWARD' and r['choices']==['card']*len(orrery.groups(e._source._env))
    mask(f,r)

def face(e,f,r):
    paired.assets(e,f,r)
    assert f.page==r['page']=='CARD_REWARD' and r['shop']['skip_available'] and not r['shop']['bowl_available']
    shown=[(int(f.state.vector[j+1]),int(f.state.vector[j+2])) for j in range(322,706,6) if f.state.vector[j]==1 and f.state.vector[j+4:j+6]==(0,1)]
    exact=[[c['id'],c['upgrades']] for c in r['shop']['cards']]
    assert names(e,[shown])[0]==exact
    assert [x['name'].lower() for x in r['shop']['cards']]==r['choices']
    mask(f,r,True);return exact

def mapped(e,f,r,groups):
    assert f.state.vector[6]==5 and f.supported_actions[176] and r['page']=='MAP' and 'return' in r['commands']
    paired.assets(e,f,r)
    memory=f.state.vector[orrery.MEMORY_OFFSET:706]
    assert memory[:6]==(15,0,0,0,1,0)
    rows=[tuple(memory[j:j+6]) for j in range(6,len(memory),6) if memory[j]]
    assert rows==[(1,k,u,n,1,0) for n,b in enumerate(groups) for k,u in b]

def paired_case(ed,i):
    target,pick=SELECTIONS[i];prefix='CITY_' if i==7039 else ''
    e,s,f,a,ack=paired.purchase(ed,i);record=paired.native(f'{prefix}CLAIM_{i}_{target}_{pick}.json.gz',i)
    before=record['rows'][1];paired.assets(e,f,before);sales_audit.commands(before)
    def step(old,action):
        new=source.step(s,old,action)
        problems=ed.checks.audit_frame(new)+ed.checks.audit_transition(old,action,new)
        assert not problems,(i,old.page,action,new.page,problems)
        return new
    f=step(f,a);reward(e,f,record['rows'][2])
    original=orrery.groups(e._source._env);assert len(original)==5
    receipt=e._courier_reward_process.record['orrery_purchases'][-1]
    assert original==tuple(tuple(tuple(c) for c in g) for g in receipt['card_groups'])
    assert receipt['paid']==before['gold']-record['rows'][2]['gold']
    scans=[]
    for g in range(5):
        filename=f'{prefix}BRANCH_{i}_{g}.json.gz'
        real=paired.native(filename,i)['rows']
        assert real[2]['cmd']=='choose '+str(g) and real[3]['cmd']=='skip' and real[4]['cmd']=='proceed' and real[5]['cmd']=='return' and real[6]['page']=='COMBAT_REWARD'
        f=step(f,110+g);listed=face(e,f,real[3])
        assert listed==names(e,original)[g]
        f=step(f,177);reward(e,f,real[4])
        f=step(f,171);mapped(e,f,real[5],original)
        f=step(f,176);reward(e,f,real[6])
        scans.append(dict(bundle=g,cards=listed,source=source.files.sha(HERE/filename)))
    select,card,settled=record['rows'][2:]
    assert select['cmd']=='choose '+str(target) and card['cmd']=='choose '+str(pick)
    f=step(f,110+target);face(e,f,card)
    f=step(f,110+pick);reward(e,f,settled)
    assert len(settled['deck'])==len(card['deck'])+1 and settled['deck'][:-1]==card['deck']
    assert settled['deck'][-1][:2]==scans[target]['cards'][pick]
    assert orrery.groups(e._source._env)==original[:target]+original[target+1:]
    output=dict(index=i,old_prefix_acknowledgements=ack,action=a,bundles=scans,paid=receipt['paid'],selected=[target,pick],
                actual_card=settled['deck'][-1][:2],on_gain_gold=settled['gold']-card['gold'],
                claim=source.files.sha(HERE/f'{prefix}CLAIM_{i}_{target}_{pick}.json.gz'))
    process_file=next(HERE.glob(f'{prefix}PROCESS_{i}_*.json.gz'))
    obs=paired.native(process_file.name,i)['streams']
    x,y,count=gift_purchase.presentation(tuple(map(int,obs['before'])),obs['pitch'],1)
    assert [x,y]==list(map(int,obs['after'])) and count==6 and obs['price']==receipt['paid']
    output['process']={'original':source.files.sha(process_file),'draws':count}
    if i==5265:
        second=paired.native('VISIBLE_RETURN_5265.json.gz',i)['rows']
        e,s,f,a,_=paired.purchase(ed,i);f=step(f,a);reward(e,f,second[2])
        f=step(f,176);assert f.page=='SHOP_ROOM';paired.assets(e,f,second[3])
        f=step(f,110);assert f.page=='SHOP_SCREEN';paired.assets(e,f,second[4])
        product=second[4]['choices'][int(second[4]['cmd'].split()[1])]
        j=next(j for j,item in enumerate(second[4]['shop']['cards']) if item['name'].lower()==product)
        row=next(o for o in source.store.observe(e,f)['offers'] if o['slot']==j and o['kind']==1)
        assert row['visible'] and row['enabled'] and paired.canon(row['name'])==paired.canon(second[4]['shop']['cards'][j]['id'])
        f=step(f,row['public']);paired.assets(e,f,second[5])
        output['second_purchase']={'card':product,'paid':second[4]['gold']-second[5]['gold'],'action':row['public']}
    return output

def run():
    ed=orrery_candidate;rows=[]
    for i in SELECTIONS:
        r=paired_case(ed,i);rows.append(r);print(i,r['actual_card'],r['on_gain_gold'],flush=True)
    source.files.write(HERE/'ORRERY_PAIRS.json',dict(signature=ed.interface_signature().state_sha256,rows=rows))
if __name__=='__main__':run()
