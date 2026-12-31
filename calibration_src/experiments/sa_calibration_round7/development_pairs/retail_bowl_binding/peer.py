"""Follow the ordinary native policy, then take the first physical Singing Bowl instead."""
import json,sys
from pathlib import Path
import original_peer as original

base_choose=original.select_action
base_record=original.record
BRANCH='choose the native Singing Bowl'

def choose(snap,previous,tools):
    g=snap['raw'].get('game_state',{})
    if g.get('screen_type')!='CARD_REWARD' or not g['screen_state'].get('bowl_available'):return base_choose(snap,previous,tools)
    options=g['choice_list'];assert options.count('bowl')==1
    pos=options.index('bowl');aid=110+pos;act=tools[0].from_id(aid);legal=tools[1](snap['raw'])
    assert aid in legal and act.to_command()=='choose '+str(pos)
    return aid,act.to_command(),None,act,legal,BRANCH

def record(path,row):
    base_record(path,row)
    if path.name=='ACTIONS.jsonl' and row.get('reason')==BRANCH:
        assert row['before']['raw']['game_state']['screen_type']=='CARD_REWARD'
        dest=path.parent/'PEER_RESULT.json';tmp=dest.with_suffix('.tmp')
        tmp.write_text(json.dumps(dict(status='target_branch_settled',actions=row['index'])));tmp.replace(dest)
        raise SystemExit(0)

original.select_action=choose;original.record=record
original.main(Path(sys.argv[1]))
