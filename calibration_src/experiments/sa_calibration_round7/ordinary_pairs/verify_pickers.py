"""Inspect every original card occurrence with the potion still in its physical belt slot."""
from .. import campaign, physical_cards_and_bronze as edition, verified_wheel_and_fish as previous
from ..death_family.verify import to,step
from ..wall.verify import legal
from ..combat_edges.last_stops.choices import session as hand
from ..bonfire_colorless import session as colored
from . import camp_cards

ROOT=campaign.HERE
HERE=ROOT/'ordinary_pairs'
WAR=8226537648168354259
CAMP=6203414380998270825

def start(seed,ed=edition):
    data=campaign.read(ROOT/'development_pairs'/'remaining-v67'/f'{seed}.json')
    return to(ed,seed,data['actions'])

def warcry(i,op,preview):
    e,s,f=start(WAR)
    cards=hand.cards(e)
    assert legal(f)==[71,106,110,111,112,113,114] and not f.action_gaps
    if preview:f=step(s,f,110+i)
    if op is not None:
        if op==71:assert f.state.vector[989]==0
        f=step(s,f,op)
        assert f.state.vector[18]==0 and f.state.vector[989]==0 and not f.action_gaps
        assert hand.cards(e)==cards
        if op==71:assert any(f.state.vector[3173:3223])
    if not preview:f=step(s,f,110+i)
    assert f.supported_actions[172] and f.supported_actions[179]
    f=step(s,f,172);after=hand.cards(e)
    assert after[2]==cards[2]+(cards[0][i],)
    assert after[0]==cards[0][:i]+cards[0][i+1:]
    assert f.state.vector[989]==int(op==71)
    return dict(card=i,object=cards[0][i],belt_action=op,preview_before_bottle=preview,artifact=f.state.vector[989],
                moved_to_top=after[2][-1],destination=f.page)

def fire(i,discard=False):
    e,s,f=start(CAMP);p=e._r7_picker
    assert legal(f)==[105,*range(110,124)] and not f.action_gaps
    before=camp_cards.shrine.current_deck(e);pos=p.positions[i];chosen=before[pos];name=e._source._backend.CARD_IDS[chosen[0]-1]
    start_hp=f.state.vector[:2];expected=colored.expected_health(colored.RARITY[name],*start_hp)
    assert f.state.vector[17]==15
    f=step(s,f,110+i)
    if discard:f=step(s,f,105)
    assert legal(f)==([172,173] if discard else [105,172,173])
    restored=step(s,f,173);assert camp_cards.shrine.current_deck(e)==before
    f=step(s,restored,110+i);f=step(s,f,172)
    assert f.state.vector[:2]==expected and camp_cards.shrine.current_deck(e)==before[:pos]+before[pos+1:]
    assert f.state.vector[17]==(0 if discard else 15)
    f=step(s,f,110);assert f.state.vector[6]==5
    return dict(action=110+i,card=name,position=pos,rarity=colored.RARITY[name],health=expected,discard=discard)

def main():
    _,_,a=start(WAR,previous);_,_,b=start(CAMP,previous)
    assert 71 not in legal(a) and 106 not in legal(a) and 122 not in legal(b)
    sample=next(r for r in campaign.read(ROOT/'bonfire_colorless'/'ORIGINAL.json')['cases'] if r['case']=='colorless-Dramatic Entrance')
    assert sample['after_hp']==[66,66] and sample['cancel_preserved_exact_objects']
    w=[warcry(i,op,preview) for i in range(5) for op in (71,106) for preview in (False,True)]
    bonuses=[fire(i) for i in range(14)]+[fire(12,True)]
    assert bonuses[12]['card']=='Dramatic Entrance' and list(bonuses[12]['health'])==sample['after_hp']
    campaign.write(HERE/'PICKERS.json',dict(edition=edition.__name__,warcry=w,bonfire=bonuses,
                     source_bonfire=sample,original_potion_effects=campaign.sha(ROOT/'selection_inventory/queued_drinks/ORIGINAL.json')))
    print(len(w),len(bonuses),flush=True)
if __name__=='__main__':main()
