"""Re-request unchanged retail decisions while initial attack labels settle; submit no game input during the wait."""
import json
from pathlib import Path
from time import monotonic

started={}
seen=set()

def needs_wait(index,game,journal):
    if index not in (5,335,336,337):return False
    monsters=game.get('combat_state',{}).get('monsters',[])
    if not monsters:return False
    data=[[m['id'],m['move_id'],m['intent'],m.get('move_base_damage'),m.get('move_adjusted_damage'),m['move_hits']] for m in monsters]
    key=(index,json.dumps(data),game['screen_type'])
    now=monotonic()
    if index not in started:started[index]=now
    if key not in seen:
        seen.add(key)
        with Path(str(journal)+'.initial-attack.jsonl').open('a') as fd:
            fd.write(json.dumps(dict(step=index,elapsed=round(now-started[index],3),screen=game['screen_type'],monsters=data,resources=[game['current_hp'],game['max_hp'],game['gold'],game['floor'],game['act']]))+'\n')
    unsettled=any(m['intent']=='DEBUG' and m.get('move_adjusted_damage',-1)<0 for m in monsters)
    return unsettled and now-started[index]<9
