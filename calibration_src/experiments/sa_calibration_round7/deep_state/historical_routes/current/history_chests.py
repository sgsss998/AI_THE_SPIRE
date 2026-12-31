"""Follow original record names, purchases and purges; log all matches and deviations."""
from copy import deepcopy
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
from silent_env.observation import schema
from .first import RUNS,read,write,HERE,CARD,RELIC,option_row,normalize,decision_history
from ...endgame_search.conserve import route
from .fish import candidate

def ids():
    text=(HERE.parents[4]/'vendor/sts_lightspeed/include/constants/SaveFileMappings.h').read_text()
    return {normalize(saved):wire for domain,wire,saved in re.findall(r'\{(CardId|RelicId)::(\w+),\s*"([^"]+)"\}',text)}

def chooser(original):
    lookup=ids()
    def mapped(name):
        key=normalize(name.split('+')[0])
        return lookup.get(key,key)
    human=deepcopy(original)
    for x in human['card_choices']:x['picked']=mapped(x['picked'])
    for x in human['campfire_choices']:
        if 'data' in x:x['data']=mapped(x['data'])
    for x in human['boss_relics']:x['picked']=mapped(x['picked'])
    human['items_purchased']=[mapped(x) for x in human['items_purchased']]
    base=decision_history(human)
    removes={int(k):mapped(x) for k,x in zip(human['items_purged_floors'],human['items_purged'])}
    wanted={int(x['floor']):x['picked'] for x in human['card_choices']}
    events={int(x['floor']):x for x in human['event_choices']}
    actual_events={i+1:n for n,i in schema()['enums']['Event'].items()}
    cases={('BIG_FISH','Donut'):1,('WORLD_OF_GOOP','Gather Gold'):0,('THE_NEST','Stole From Cult'):0}
    started=set();used=set();history=[];opened=set();skipped=set()
    def choose(f,legal):
        v=f.state.vector;floor=int(v[3]);screen=int(v[6]);page=f.page
        rows={a:option_row(v,a) for a in legal if 110<=a<170}
        a=base(f,legal);note=None
        if page=='BOSS_CHEST_ROOM' and int(v[4]) not in opened and 110 in legal:
            opened.add(int(v[4]));a=110;note='inspect original boss relic offers'
        if page=='BOSS_RELIC_PICKER' and a is None and rows:
            a=min(rows);note='inspect and choose available boss relic'
        if page=='SHOP_SCREEN' and floor in removes and floor not in started and a in (None,178):
            button=next((j for j,r in rows.items() if r and r[0]==11),None)
            if button is not None:a=button;started.add(floor);note='open original purge'
        if page=='SHOP_GRID' and floor in removes:
            match=next((j for j,r in rows.items() if r and r[0]==1 and normalize(CARD[r[1]])==normalize(removes[floor])),None)
            if match is not None:a=match;note='matching purge '+removes[floor]
        if page=='SHOP_GRID_CONFIRM' and floor in started and 172 in legal:a=172;note='confirm purge';used.add(floor)
        if page=='COMBAT_REWARD':
            for j,r in rows.items():
                if r and r[0]==5 and not v[14] and r[1]==2:a=j;note='take sapphire key';break
                if r and r[0]==5 and not v[13] and r[1]==1:a=j;note='take emerald key';break
            else:
                if floor in skipped and a in rows and rows[a][0]==15 and 171 in legal:a=171;note='leave already skipped pack'
        if page=='CARD_REWARD' and a==177:skipped.add(floor)
        if screen==1 and floor in events and page=='DELEGATED':
            ev=events[floor];actual=actual_events.get(int(v[9]));label=ev['player_choice']
            target=cases.get((actual,label))
            if actual=='GOLDEN_IDOL' and label=='Lose Max HP':target=0 if any(r[:2]==(8,0) for r in rows.values()) else 4
            if actual=='DEAD_ADVENTURER' and label.startswith('Searched'):target=0
            if target is not None:
                pick=next((j for j,r in rows.items() if r[:2]==(8,target)),None)
                if pick:a=pick;note='original event choice'
            history.append(dict(floor=floor,page=page,source=ev['event_name'],actual=actual,wanted=label,match=note,action=a))
        if note or page in ('CARD_REWARD','SHOP_SCREEN','BOSS_RELIC_PICKER','NEOW_OFFERS') or screen==7:
            history.append(dict(floor=floor,page=page,wanted=wanted.get(floor) if page=='CARD_REWARD' else None,note=note,action=a,
                                current_gold=int(v[2]),current_hp=int(v[0]),options=[(k,r[:4]) for k,r in rows.items() if r]))
        return a
    return choose,history

def run(name,prefix_file=None):
    import json
    rec,=RUNS.glob('*THE_SILENT/'+name+'.run');human=json.loads(rec.read_text())
    choose,history=chooser(human)
    seed=int(human['seed_played'])%(2**64)
    pre=read(HERE/prefix_file)['actions'] if prefix_file else []
    result=route(seed,candidate,prefix=pre,pick=choose,cap=2100)
    result.update(historical_name=rec.name,historical_sha256=sha256(rec.read_bytes()).hexdigest(),source_game=human['build_version'],
                  source_seed=human['seed_played'],source_terminal_floor=human['floor_reached'],historical_matches=history)
    label='old-prefix' if prefix_file else 'fresh'
    write(HERE/f'{name}-physical-{label}.json',result);print(name,result['peak'],result['reason'],result['end'],len(result['actions']),flush=True)
if __name__=='__main__':
    import sys
    run(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else None)
