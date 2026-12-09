"""Try the other three-key ordinary seed from its own recorded Neow opening."""
from pathlib import Path
from . import natural
from .rebirth import edition
from .rebirth.continue_route import fight
from ...deep_state.endgame_search import tournament as sim
RECORD=next((natural.HERE.parents[1]/'deep_state').rglob('spare-health-542-111.json'))
def run():
    g=natural.campaign.read(RECORD);moves=[];presentations=[];e,s,f=sim.at(edition,g['seed'],[])
    for i,a in enumerate(g['actions']):
        if f.state.vector[3]==50:break
        if not f.supported_actions[a] and f.page in ('KNOWING_SKULL_INTRO','KNOWING_SKULL_LEAVE') and [j for j,on in enumerate(f.supported_actions) if on]==[110]:
            key=f.state.vector;page=f.page;f=sim.step(s,f,110)
            assert f.state.vector[:5]==key[:5] and f.state.vector[11:22]==key[11:22] and f.state.vector[706:898]==key[706:898]
            moves.append(110);presentations.append(dict(previous_index=i,official_page=page,public_action=110))
        if not f.supported_actions[a] and f.page=='REST_PROCEED' and [j for j,on in enumerate(f.supported_actions) if on and j>=110]==[171]:
            before=f.state.vector;f=sim.step(s,f,171);moves.append(171)
            assert before[:5]==f.state.vector[:5] and before[16:22]==f.state.vector[16:22] and before[706:898]==f.state.vector[706:898]
            presentations.append(dict(previous_index=i,official_page='REST_PROCEED',public_action=171))
        if not f.supported_actions[a] and f.state.vector[6]==5 and [j for j,on in enumerate(f.supported_actions) if j>=110 and on]==[110]:
            before=f.state.vector;f=sim.step(s,f,110);moves.append(110)
            assert f.state.vector[3]==before[3]+1
            presentations.append(dict(previous_index=i,forced_map_edge=110,from_floor=int(before[3]),to_floor=int(f.state.vector[3])))
        if not f.supported_actions[a]:break
        f=sim.step(s,f,a);moves.append(a)
    state=natural.current(e,f)
    natural.campaign.write(natural.HERE/'other-ordinary.json',dict(seed=g['seed'],source=str(RECORD.relative_to(natural.HERE.parents[1])),source_sha=natural.campaign.sha(RECORD),actions=moves,end=state,
        verified_acknowledgements=presentations,next_original_action=g['actions'][i]))
    print(len(moves),state['floor'],state['hp'],state['legal'],flush=True)
    if state['floor']==50 and state['legal'] and all(state['keys']):
        first='twins' if {m['id'] for m in state['monsters']}=={'DECA','DONU'} else 'awakened'
        fight('other-ordinary.json','other-first-physical',first,23)
        g=natural.campaign.read(natural.HERE/'other-first-physical.json')
        if g['end']['floor']==51 and not g['end']['done']:fight('other-first-physical.json','other-second','awakened',41)
if __name__=='__main__':run()
