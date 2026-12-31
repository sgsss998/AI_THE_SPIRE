"""Replay all five naturally offered cards including deselection and optional Fairy discard."""
from copy import deepcopy
from hashlib import sha256
from . import candidate,session
from .port import HERE_OUT, public
from ...first import read,write,CARD
from .....endgame_search.tournament import at,step

def run():
    original=read(HERE_OUT/'cascade-v81.json')
    blocked=read(HERE_OUT/'BLOCKED.json')
    assert not original['end']['legal'] and blocked['publication']['legal']==list(range(110,115))
    choices=[]
    wrong=[]
    sig=candidate.interface_signature().metadata()
    for selected in range(5):
        e,s,f=at(candidate,original['seed'],original['actions'])
        offered=public(f)['legal']
        assert offered==[105,110,111,112,113,114] and f.policy_mask==f.supported_actions,(offered,f.action_gaps)
        raw=e._raw
        physical=session.picker.cards(e)
        if selected==0:
            assert session.roster(e._current,blocked['physical'])
            for condition in ('pending effect','reordering','live cultist','unawakened','escaping'):
                witness=deepcopy(blocked['physical'])
                if condition=='pending effect':witness['queue']+=1
                elif condition=='reordering':witness['physical_order']=[1,0,2]
                elif condition=='live cultist':witness['rows'][0]['hp']=1
                elif condition=='unawakened':witness['rows'][2]['powers']['CURIOSITY']=2
                else:witness['rows'][0]['escaping']=True
                assert not session.roster(e._current,witness),condition
                wrong.append(condition)
        actions=[]
        def take(a):
            nonlocal f
            assert f.supported_actions[a] and f.policy_mask==f.supported_actions,(a,public(f))
            f=step(s,f,a);actions.append(a)
        take(110+selected)
        assert f.state.vector[28]==1 and f.state.vector[2684+selected]==-1
        take(179)
        assert f.state.vector[28]==0 and f.state.vector[2684+selected]==5
        # Cancelling a card returns it to the end of the displayed hand. Locate that same instance again.
        take(110+int(f.state.vector[2684+selected])-1)
        if selected==0:
            take(105)
            assert f.state.vector[17]==0 and session.picker.cards(e)==physical
            assert f.state.vector[2684+selected]==-1
        take(172)
        hand,discard,draw,nightmares,counts=session.picker.cards(e)
        old=physical[0][selected]
        assert hand[-1]==old and nightmares[-1][:3]==old[:3] and counts[-1]==3
        assert f.state.vector[0]==13 and f.state.vector[1098]==320
        choices.append(dict(card=CARD[old[0]],instance=old[1],upgrades=old[2],actions=actions,
            queued_card=nightmares[-1],copies=counts[-1],post=public(f)))
        write(HERE_OUT/'NATURAL_BRANCHES.json',dict(signature=sig,prefix=len(original['actions']),
            seed=original['seed'],first_old_failure=original['end'],choices=choices,
            rejected=wrong,session_sha=sha256((HERE_OUT/'session.py').read_bytes()).hexdigest()))
        print(selected,choices[-1]['card'],public(f)['legal'],flush=True)

if __name__=='__main__':run()
