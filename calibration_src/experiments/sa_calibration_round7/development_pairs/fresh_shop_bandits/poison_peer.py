"""Send a physical Poison Potion to one of the three original Sentries during Survivor's selection."""
import json
import sys
from pathlib import Path
import original_peer
from native_menu import select

prior=original_peer.select_action
record=original_peer.record
target,prefix=map(int,Path(__file__).with_name('poison_target').read_text().split())

def choose(snap,previous,tools):
    ordinary=select(snap,previous,tools,prior)
    if not previous or previous['index']!=prefix:
        return ordinary
    raw=snap['raw']
    game=raw['game_state']
    assert game['screen_type']=='HAND_SELECT' and 'potion' in raw['available_commands']
    assert [m['current_hp'] for m in game['combat_state']['monsters']]==[31,33,34]
    bottle=game['potions'][1]
    assert bottle['id']=='Poison Potion' and bottle['can_use'] and bottle['requires_target']
    choices=[76,81,86]
    aid=choices[target]
    action=tools[0].from_id(aid)
    cmd=action.to_command()
    assert cmd==f'potion use 1 {target}'
    return aid,cmd,None,action,sorted(set(ordinary[4]+choices)), 'throw from hand selection'

def save(path,row):
    record(path,row)
    if path.name=='ACTIONS.jsonl' and row['index']>=92:
        marker=path.parent/'PEER_RESULT.json'
        temp=marker.with_suffix('.partial')
        temp.write_text(json.dumps(dict(status='target_branch_settled',actions=row['index'])))
        temp.replace(marker)
        raise SystemExit(0)

original_peer.record=save
original_peer.select_action=choose
original_peer.main(Path(sys.argv[1]))
