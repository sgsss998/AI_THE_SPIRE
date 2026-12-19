"""Compare the actual original-game open, every displayed prize, and the result of each physical claim."""
from pathlib import Path
from . import candidate
from .capture import HERE,CASES,files,replay,step,deck,relics,REL,POTIONS,core_pools,observer,words
from ...linked_loot import bottle

def model(f,e):
    raw=f.state.vector; names=e._source._backend.CARD_IDS;ids=core_pools()[0]
    return dict(hp=list(map(int,raw[:2])),gold=int(raw[2]),deck=[[names[c-1],int(u)] for c,u in deck(raw)],
                relics=[[ids[REL[k]],int(n)-1] for k,n in relics(raw)],
                belt=[POTIONS.get(k,'Potion Slot') if k else 'Potion Slot' for k in raw[17:17+int(raw[16])]],
                sapphire=bool(raw[14]),card=list(words(observer().audit(e._source._env)['all_rng'][2])))

def native(row):
    return {k:row[k] for k in ('hp','gold','deck','relics','belt')}|dict(sapphire=row['game']['sapphire'],card=list(map(int,row['game']['card'])))

def menus(f):
    v=f.state.vector;ids=core_pools()[0];rows=[]
    for j in range(322,706,6):
        if not v[j]:continue
        kind,n,linked=map(int,v[j:j+3])
        if kind==4:rows.append(['GOLD',n])
        elif kind==2:rows.append(['RELIC',ids[REL[n]]])
        elif kind==5:rows.append(['SAPPHIRE_KEY',ids[REL[linked]]])
        else:raise ValueError(('Unexpected chest row',kind))
    return rows

def offers(row):
    return [[r['reward_type'],r.get('gold') if r['reward_type']=='GOLD' else (r.get('relic') or r['link'])['id']] for r in row['rows']]

def run(i,branch):
    data=files.read(HERE/f'INPUT_{i}.json');record=HERE/f'ORIGINAL_{i}_{branch}.json';real=files.read(record)
    e,s,f=replay(candidate,data['job'],data['inputs'][:-1]);logs=[]
    def check(label,observed,expected):
        differences={k:[expected.get(k),observed.get(k)] for k in set(expected)|set(observed) if observed.get(k)!=expected.get(k)}
        logs.append(dict(stage=label,model=observed,original=expected,different=differences))
    for row in real['rows']:
        check(row.get('target','after claim'),model(f,e),native(row))
        if row['screen']=='COMBAT_REWARD':
            expected=offers(row);shown=menus(f)
            check('offered rows',dict(items=shown),dict(items=expected))
        label=row.get('target')
        if not label:break
        if label=='open':act=110
        elif label=='grid':
            slots=e._source._tornado_slots;deck_view=bottle.observer().deck(e._source._env);card_names=e._source._backend.CARD_IDS
            visible=[[card_names[deck_view[j][0]-1],int(deck_view[j][1])] for j,k in slots]
            check('picker physical order',dict(cards=visible),dict(cards=row['offered']))
            act=110
        elif label=='confirm':continue
        else:
            index=next(j for j,entry in enumerate(offers(row)) if entry[0]==label)
            act=110+index
        if not f.supported_actions[act]:
            logs.append(dict(stage='availability',different={'missing_action':act}));break
        f=step(s,f,act)
    final=real['rows'][-1]
    if final.get('bottled'):
        physical=bottle.observer().deck(e._source._env);card_names=e._source._backend.CARD_IDS
        marked=[dict(index=j,id=card_names[k-1],upgrades=int(u)) for j,(k,u,_,flag) in enumerate(physical) if flag]
        check('permanent bottle position',dict(marked=marked),dict(marked=final['bottled']))
        positions=[2,0,0,0];positions[1 if i==3934 else 2]=final['bottled'][0]['index']+1
        check('encoded bottle position',dict(fields=list(map(int,f.state.vector[3114:3118]))),dict(fields=positions))
    result=dict(index=i,branch=branch,original_sha256=files.sha(record),signature=candidate.interface_signature().state_sha256,
                matched=all(not r['different'] for r in logs),first_difference=next((r['stage'] for r in logs if r['different']),None),checks=logs)
    files.write(HERE/f'PAIRED_{i}_{branch}.json',result)
    print(i,branch,result['matched'],result['first_difference'],flush=True)
    return result
if __name__=='__main__':
    import sys
    for i in CASES:
        for k in ('SAPPHIRE_KEY','RELIC','GRID'):
            if (HERE/f'ORIGINAL_{i}_{k}.json').exists():run(i,k)
