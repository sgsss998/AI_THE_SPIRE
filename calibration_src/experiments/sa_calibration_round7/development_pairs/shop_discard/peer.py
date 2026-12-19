"""Buy an identified bottle, discard one specified physical belt slot, then buy a different shelf bottle."""
import json
import sys
from pathlib import Path
import original_peer as native

slot=int(Path(__file__).with_name('drop_slot').read_text())
choose_ordinary=native.select_action
save=native.record

def choose(snap,previous,tools):
    game=snap['raw']['game_state']
    if game['floor']!=3 or game['screen_type']!='SHOP_SCREEN':
        return choose_ordinary(snap,previous,tools)
    label=previous['reason'] if previous else ''
    if label=='fill belt':
        assert [item['id'] for item in game['potions']]==['Energy Potion','Explosive Potion']
        aid=105+slot
        reason='drop tested slot'
    else:
        reason='buy after discard' if label=='drop tested slot' else 'fill belt'
        name='weak potion' if reason=='buy after discard' else 'explosive potion'
        assert game['choice_list'].count(name)==1
        aid=110+game['choice_list'].index(name)
    legal=tools[1](snap['raw'])
    assert aid in legal
    action=tools[0].from_id(aid)
    return aid,action.to_command(),None,action,legal,reason

def record(path,row):
    save(path,row)
    if path.name=='ACTIONS.jsonl' and row['reason']=='buy after discard':
        dest=path.parent/'PEER_RESULT.json'
        tmp=dest.with_suffix('.tmp')
        tmp.write_text(json.dumps(dict(status='target_branch_settled',actions=row['index'])))
        tmp.replace(dest)
        raise SystemExit(0)

native.select_action=choose
native.record=record
native.main(Path(sys.argv[1]))
