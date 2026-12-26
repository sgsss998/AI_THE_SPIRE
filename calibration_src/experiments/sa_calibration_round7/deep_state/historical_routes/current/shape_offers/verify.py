"""Replay all four original attack-potion gambles on the same ordinary game state."""
from pathlib import Path
from hashlib import sha256
from .....combat_edges.residual import retail
from ....endgame_search.tournament import at,step,read,write
from .....selection_inventory.card_potions import session as objects
from . import candidate,session
HERE=Path(__file__).resolve().parent
def verify():
    row=read(HERE.parent/'1718091506-physical-fresh-669-resume-boss-relic.json')
    branches=[]
    for choice in (110,111,112,177):
        e,s,f=at(candidate,row['seed'],row['actions'][:-1])
        prior=f;f=step(s,f,70);raw=e._raw;v=f.state.vector
        assert [i for i,on in enumerate(f.supported_actions) if on]==[110,111,112,177] and f.policy_mask==f.supported_actions
        faces=tuple(int(v[k]) for k in (323,329,335));assert faces==(23,91,92)
        assert not any(v[17:22]) and [int(v[i]) for i in (994,1046,1098)]==[53,20,0]
        assert not session.potion_offer(prior,71,f,raw,e._source._backend)
        cards=objects.extension().cards(e._source._env)[0]
        f=step(s,f,choice);after=objects.extension().cards(e._source._env)[0];got=f.state.vector
        if choice==177:assert after==cards
        else:
            assert len(after)==len(cards)+1 and after[:-1]==cards and after[-1][0]==faces[choice-110],(cards,after)
            assert after[-1][-1]==0 and int(got[1253+6*(len(after)-1)+2])==0,got[1253+6*(len(after)-1):1259+6*(len(after)-1)]
        assert f.policy_mask==f.supported_actions and not (set(range(30,40))&{i for i,on in enumerate(f.supported_actions) if on})
        assert got[993:1253]==v[993:1253] and got[:17]==v[:17]
        branches.append(dict(public_action=choice,faces=faces,actual_hand_before=cards,actual_hand_after=after,health=got[0]))
    report=dict(seed=row['seed'],public_prefix=row['actions'],branches=branches,independent_original_offers=retail.offers(),
                original_rules=retail.rules(),source_hash=sha256((HERE/'session.py').read_bytes()).hexdigest())
    write(HERE/'RESULT.json',report)
if __name__=='__main__':verify()
