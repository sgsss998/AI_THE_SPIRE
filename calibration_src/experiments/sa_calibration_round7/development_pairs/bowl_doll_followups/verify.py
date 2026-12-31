"""Replay branch evidence and verify that independently corrupted results fail the same comparison."""
from copy import deepcopy
from dataclasses import replace
from experiments.ordinary_reward_hooks193.audit import dump
from . import edition,original,paired,source,session

def native_rules():
    wanted={'relics.Matryoshka':('<init>','onChestOpen','setCounter'),'relics.MealTicket':('justEnteredRoom',),
            'relics.Shuriken':('atTurnStart','onVictory'),'relics.Ectoplasm':('<init>',),'rewards.chests.AbstractChest':('open',)}
    rows=[]
    for name,methods in wanted.items():
        for desc,body in dump((name,))[name].items():
            if desc.split('(')[0] in methods:rows.append((name,desc,body))
    text=next(body for name,desc,body in rows if name=='relics.Matryoshka' and desc=='onChestOpen(Z)V')
    assert any('IFLE' in line for line in text) and any('BIPUSH -2' in line for line in text)
    return dict(original=paired.RETAIL,methods=rows,last_charge='Matryoshka starts at 2; on ordinary opened chests only positive counters confer a drop. At zero it sets -2 and usedUp. With this relic in inventory, wire 0 identifies exhaustion.')

def negatives():
    tests=[]
    def corrupt(case,j,k,value,name):
        data=source.campaign.read(source.HERE/'PAIRED.json')
        br=next(row for row in data['branches'] if row['branch']==case)
        clean=paired.retail(source.campaign.read(source.HERE/f'RETAIL_{case}.json')['rows'][j])
        model=br['frames'][j]['state'];paired.compare(model,clean)
        altered=deepcopy(clean);altered[k]=value(altered[k])
        try:paired.compare(model,altered)
        except ValueError:tests.append(name);return
        raise AssertionError(name)
    corrupt('bowl-gold-potion',1,'stats',lambda v:[v[0],v[1],v[2]+14,v[3]],'Ectoplasm wrongly gains 14 gold')
    corrupt('bowl-gold-potion',2,'belt_legal',lambda v:[[True,True],v[1]],'fear potion drink offered')
    corrupt('bowl-gold-potion',5,'slots',lambda v:['FearPotion',v[1]],'discard did not remove fear potion')
    corrupt('bowl-gold-potion',6,'stats',lambda v:[v[0]-2,v[1],*v[2:]],'Bowl only increases max HP')
    corrupt('bowl-first-card',2,'deck',lambda v:v[:-1]+[['Outmaneuver',0]],'wrong physical card acquired')
    corrupt('chest-key-first',0,'rewards',lambda v:[v[0],v[1],['sapphire_key','MealTicket']],'sapphire bound to bonus relic')
    corrupt('chest-key-first',1,'rewards',lambda v:[['relic','Shuriken']],'wrong item remains after sapphire')
    corrupt('chest-key-first',1,'keys',lambda v:[v[0],v[1],False],'missing blue key')
    corrupt('chest-meal-key',1,'stats',lambda v:[v[0]+15,*v[1:]],'Meal Ticket heals inside treasure room')
    corrupt('chest-meal-key',1,'rewards',lambda v:v[:-1],'taking independent Meal Ticket removes sapphire option')
    corrupt('chest-meal-shuriken',2,'slots',lambda v:['Potion Slot','SteroidPotion'],'wrong physical potion discarded')
    corrupt('chest-shuriken-first',1,'rewards',lambda v:v+[['sapphire_key','Shuriken']],'sapphire still claimable after Shuriken')
    corrupt('chest-pass',1,'held',lambda v:v+[['MealTicket',-1]],'leaving claims an uncollected item')
    ref=source.campaign.read(source.HERE/'RETAIL_chest-key-first.json')['chest_trace']
    paired.compare_open(ref)
    for field in ('common','uncommon','rare','relic','treasure','doll'):
        f=deepcopy(ref)
        if field=='doll':f[field]=-1
        elif field in ('relic','treasure'):f[field][2]+=1
        else:f[field]=list(reversed(f[field]))
        try:paired.compare_open(f)
        except AssertionError:tests.append('changed post-open '+field);continue
        raise AssertionError(field)
    original_case=source.retained(7039)
    e,s,f=source.replay(edition,original_case['job'],original_case['actions'][:-1]);before=replace(f,state=replace(f.state,vector=e._raw.raw_base));after=source.step(s,f,original_case['actions'][-1])
    # Check the unprojected chest opening before presentation to the model changes page rows.
    raw=replace(after,state=replace(after.state,vector=e._raw.raw_base))
    assert session.last_charge(before,raw)
    for key,idx,value in [('different HP',0,raw.state.vector[0]-1),('key already claimed',14,1),('doll spent twice',next(i for i in range(32,112,2) if raw.state.vector[i]==session.chests.DOLL)+1,1)]:
        w=list(raw.state.vector);w[idx]=value
        assert not session.last_charge(before,replace(raw,state=replace(raw.state,vector=tuple(w)))),key
        tests.append(key)
    return tests

def card_instances():
    checked=[]
    for label,(index,plan) in original.PLANS.items():
        rows=source.campaign.read(source.HERE/f'RETAIL_{label}.json')['rows']
        for j,action in enumerate(plan):
            if not action.startswith('take'):continue
            selected=rows[j]['cards'][int(rows[j]['cmd'].split()[1])]
            assert selected==rows[j+1]['deck'][-1] and rows[j+1]['deck'][:-1]==rows[j]['deck']
            checked.append(dict(branch=label,card=selected[0],upgrades=selected[1],uuid=selected[2]))
    assert {r['card'] for r in checked}=={'Catalyst','Outmaneuver','Endless Agony'}
    return checked

def run():
    rules=native_rules();source.campaign.write(source.HERE/'RETAIL_RULES.json',rules)
    neg=negatives();out=source.campaign.read(source.HERE/'PAIRED.json')
    natural=[source.campaign.read(source.HERE/f'NATURAL_{i}.json') for i in (5965,7039)]
    sig=edition.interface_signature()
    assert all(r['signature']==sig.state_sha256 and r['repeat']['matched'] for r in natural)
    assert out['edition']==sig.metadata()
    report=dict(signature=sig.metadata(),original=paired.RETAIL,original_branches=len(out['branches']),original_frames=out['states'],selected_card_instances=card_instances(),
                accepted_inputs=out['confirmed_inputs'],rejected_drinks=out['rejected_drinks'],negative_checks=neg,
                natural=[{**{k:r[k] for k in ('index','old_steps','old_floor','floor','trace','reason','final_page','health','partial','semantics')},'inputs':len(r['actions'])} for r in natural],
                evidence='Original from recovered room/inventory on the same final development seeds. Chest items generated by retail open(), with pools and RNG checked. Natural whole runs and deterministic repeats are simulator-only.',
                test_scope='Matched all reward options, legal belt operations, hand-picked rows, deck, carried relics and counters, cash, health, keys. Verified arrival on map, excluded map route choices in the temporary room.')
    source.campaign.write(source.HERE/'RESULT.json',report)
    art={p.name:source.campaign.sha(p) for p in sorted(source.HERE.iterdir()) if p.is_file() and p.name!='FILES.json'}
    source.campaign.write(source.HERE/'FILES.json',dict(signature=report['signature'],files=art))
    print(report['original_branches'],out['states'],out['confirmed_inputs'],out['rejected_drinks'],len(neg),len(art),sig.state_sha256,flush=True)
if __name__=='__main__':run()
