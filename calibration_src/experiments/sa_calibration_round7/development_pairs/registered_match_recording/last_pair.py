"""Reproduce the fifth pair in the same original and distinguish actionable tiles from a closing animation."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from . import run

def transform(peer,choice):
    marker='                aid,cmd,key,act,legal,reason=select_action(snapshot,previous,tools)'
    assert peer.count(marker)==1
    inspect="""
                if index in (45,46) and ui=='EVENT' and g['screen_state'].get('event_id')=='Match and Keep!':
                    labels=g.get('choice_list',[])
                    if labels==['leave']:
                        record(out/'BOARD_WAIT.jsonl',dict(phase='leave',snapshot=snapshot,command_count=index))
                        finish('original_board_settled',boundary=snapshot);return
                    if index==45 and len(labels)==10 and labels[:2]==['adrenaline','neutralize']:
                        if not (out/'BOARD_WAIT.jsonl').is_file():
                            record(out/'BOARD_WAIT.jsonl',dict(phase='residual',snapshot=snapshot,command_count=index))
                        if LAST_CHOICE is None:continue
                    elif index==46:continue
"""
    peer=peer.replace(marker,inspect.replace('LAST_CHOICE',repr(choice))+marker)
    if choice is not None:
        anchor='                ident=(snapshot[\'decision_hash\'],aid)'
        override="""
                if index==45 and (out/'BOARD_WAIT.jsonl').is_file():
                    if aid!=110 or g.get('choice_list',[])[:2]!=['adrenaline','neutralize']:raise ValueError('Different last board')
                    aid=110+LAST_CHOICE
                    if aid not in legal:raise ValueError('Tile absent from original transport')
                    act=tools[0].from_id(aid);cmd=act.to_command();key=None;reason='controlled last-board transport choice'
"""
        peer=peer.replace(anchor,override.replace('LAST_CHOICE',str(choice))+anchor,1)
    compile(peer,'last_pair_peer','exec')
    return peer

def one(choice):
    name='last_auto' if choice is None else f'last_{choice}'
    run.retry(name,lambda p:transform(p,choice))
    folder=run.fresh.HERE/'development'/'random18'/name
    outcome=run.collect.json.loads((folder/'RESULT.json').read_bytes())
    assert outcome['status']=='original_board_settled'

if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(one,(None,5,9)))
