"""Replay and branch from the retail, random-seed Act II campfire, with its 21 physical cards."""
import json
from pathlib import Path
from experiments.wing_removal_640.session import current_deck
from ..endgame_search.tournament import at, step, read, write
from ..roster_offers import edition as old
from . import edition
from .session import FEAR,GAP

HERE = Path(__file__).resolve().parent
R7 = HERE.parents[1]

def data():
    folder = R7/'background_native/development/random02/recording'
    comparison = read(HERE.parent/'roster_offers/evidence/random02/COMPARISON.json')
    packet = {p['sequence']: p for p in map(json.loads,(folder/'packets.jsonl').open()) if 386<=p['sequence']<=389}
    record = packet[387]['raw']['game_state']
    rows = record['screen_state']['cards']
    deck = record['deck']
    refs = {r['uuid']:j for j,r in enumerate(deck)}
    pos = [refs[r['uuid']] for r in rows]
    assert len(set(pos))==len(pos)==21 and all(deck[j]['id']==r['id'] and not r['upgrades'] for j,r in zip(pos,rows))
    for seq,confirm in ((387,False),(388,True)):
        raw = packet[seq]['raw'];g=raw['game_state']
        assert g['screen_state']['confirm_up'] is confirm and g['floor']==23 and g['screen_state']['for_upgrade']
        assert {'potion','cancel','confirm' if confirm else 'choose'} <= set(raw['available_commands'])
        assert [(p['id'],p['can_use'],p['can_discard']) for p in g['potions']] == [('FearPotion',False,True),('Potion Slot',False,False)]
    line=[]
    for row in comparison['rows']:
        if row['original_before_hash']==packet[387]['raw_hash']:break
        if row['status']=='executed':line.append(row['public_action'])
        else:assert row['status']=='presentation_ack'
        line.extend(item[1] for item in row.get('incidental_actions',[]))
    assert len(line)==379
    return comparison['seed'],line,pos,packet

def run():
    seed,line,pos,packets=data()
    e,s,f=at(old,seed,line)
    assert f.policy_mask is None and f.action_gaps==(GAP,)
    e,s,f=at(edition,seed,line)
    assert [int(n)-203 for n in f.state.vector[2684:2684+len(pos)]]==pos
    assert f.policy_mask==f.supported_actions and not f.action_gaps
    indices = {i for i,v in enumerate(f.supported_actions) if v}
    assert indices=={105,173,*range(110,131)}
    original=current_deck(e)
    for j in range(21):
        preview=step(s,f,110+j)
        assert preview.state.vector[325+6*j]==1 and preview.state.vector[28]==1
        assert {i for i,v in enumerate(preview.policy_mask) if v}=={105,172,173}
        f=step(s,preview,173)
        assert current_deck(e)==original and f.policy_mask==f.supported_actions and not f.action_gaps
    branches=[]
    for j in (None,0,20):
        e,s,f=at(edition,seed,line)
        if j is not None:f=step(s,f,110+j)
        assert f.state.vector[17]==FEAR and f.supported_actions[105]
        f=step(s,f,105)
        assert not any(f.state.vector[17:22]) and not f.supported_actions[105] and original==current_deck(e)
        if j==20:
            f=step(s,f,172)
            slot=pos[j];expected=original[:slot]+((original[slot][0],original[slot][1]+1,*original[slot][2:]),)+original[slot+1:]
            assert current_deck(e)==expected
            f=step(s,f,171)
            assert f.state.vector[6]==5
        else:
            if j is not None:f=step(s,f,173)
            f=step(s,f,173)
            assert f.state.vector[6]==7 and f.state.vector[3]==23 and original==current_deck(e) and f.supported_actions[110]
            re=step(s,f,110)
            assert re.policy_mask==re.supported_actions and 105 not in {i for i,v in enumerate(re.policy_mask) if v}
        branches.append(dict(chosen=j,discarded=True,end_screen=f.page,deck_size=len(current_deck(e))))
    return dict(seed=seed,original_packets={n:p['raw_hash'] for n,p in packets.items()},prefix=len(line),
                retail_deck_slots=pos,all_visible_cards_previews_checked=len(pos),grid_buttons=sorted(indices),
                discard_branches=branches,signature=edition.interface_signature().metadata())

if __name__=='__main__':
    write(HERE/'RESULT.json',run())
