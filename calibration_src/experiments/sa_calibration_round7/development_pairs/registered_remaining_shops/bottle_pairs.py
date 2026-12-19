"""Check the seven original permanent objects, including all five otherwise identical Defends."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import gzip
import json
from experiments.wing_removal_640.session import observer
from ..registered_shop_acquisitions.cauldron_pairs import assets,canon
from ..registered_shop_frontiers import sales_audit
from . import bottle,bottle_candidate,source

def one(pick):
    receipt=source.HERE/f'ORIGINAL_1004_{pick}.json.gz'
    with gzip.open(receipt) as stream:game=json.load(stream)
    config=source.HERE/'POSITION_1004.json'
    assert game['source']==sales_audit.RETAIL and game['position']==source.source.files.sha(config)
    case=source.source.files.read(config)
    ed=bottle_candidate.wrap(source.edition)
    e,ss,f=source.source.replay(ed,case['job'],case['prefix'])
    shelf,grid,end=game['rows'][1:]
    assert shelf['gold']-272==grid['gold']==end['gold']==115
    assert 'potion' not in grid['commands'] and 'cancel' not in grid['commands'] and 'confirm' not in grid['commands']
    assert grid['shop']['num_cards']==1 and not grid['shop']['confirm_up']
    assert f.page==bottle.PAGE and f.policy_mask==f.supported_actions and not f.action_gaps
    assert {i for i,on in enumerate(f.supported_actions) if on}==set(range(110,117))
    assets(e,f,grid)
    deck=grid['deck']
    lookup={uid:j for j,(_,_,uid) in enumerate(deck)}
    cards=grid['shop']['cards']
    assert len(lookup)==len(deck) and len(cards)==7 and all(c['type']=='SKILL' for c in cards)
    slots=[lookup[c['uuid']] for c in cards]
    assert len(set(slots))==len(slots) and slots==sorted(slots,reverse=True)
    assert [e._inner._commands[110+i][2] for i in range(7)]==slots
    assert all(deck[j][:2]==[c['id'],c['upgrades']] for j,c in zip(slots,cards,strict=True))
    assert grid['cmd']==f'choose {pick}'
    false_mask=list(f.supported_actions);false_mask[116]=False
    altered=replace(f,policy_mask=None,action_gaps=(source.source.GAP,),supported_actions=tuple(false_mask))
    assert bottle.project(altered,e) is altered
    wrong=list(f.state.vector);wrong[17]=1
    altered=replace(f,state=replace(f.state,vector=tuple(wrong)),policy_mask=None,action_gaps=(source.source.GAP,))
    assert bottle.project(altered,e) is altered
    f=source.source.step(ss,f,110+pick)
    assert f.page=='SHOP_SCREEN'
    assets(e,f,end)
    assert grid['physical']['bottled_skills']==[] and end['physical']['bottled_skills']==[cards[pick]['uuid']]
    assert end['deck']==grid['deck']
    selected=[j for j,c in enumerate(observer().deck(e._source._env)) if c[3]]
    assert selected==[slots[pick]] and f.state.vector[3114:3118]==(2,0,slots[pick]+1,0)
    return dict(choice=pick,deck_slot=slots[pick],native_card=cards[pick]['id'],native_uuid=cards[pick]['uuid'],
                encoded_deck_slot=int(f.state.vector[3116])-1,original=source.source.files.sha(receipt),
                paid=272,after_gold=115,signature=ed.interface_signature().state_sha256)

if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:results=list(pool.map(one,range(7)))
    assert len({r['encoded_deck_slot'] for r in results if canon(r['native_card'])=='defendg'})==5
    source.source.files.write(source.HERE/'BOTTLE_PUBLIC.json',dict(choices=results,negative_checks=2*len(results)))
    print('Seven original choices, five distinct Defends, fourteen negative checks.',flush=True)
