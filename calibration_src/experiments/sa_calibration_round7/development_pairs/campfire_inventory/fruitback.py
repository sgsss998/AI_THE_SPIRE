"""Drink in the Smith list and return to the fire. Compare the public health, belt and physical upgrade."""
from pathlib import Path
from importlib import import_module
from ... import campaign
from ...wall.verify import legal
from ..following_combat.capture import replay,step
from ....wing_removal_640.session import current_deck
from .fruit import fixture
from .original import HERE,CASES

def run(module_name,name):
    edition=import_module(module_name);src=HERE/'RETAIL_886_fruitback.json'
    native=campaign.read(src)
    case=campaign.read(CASES/'cases/886.json');actions=case['actions']
    e,s,f=replay(edition,case['job'],actions[:-2])
    fixture().replace_first_fire(e._source._env)
    f=step(s,f,actions[-2])
    rows=[];error=None
    for orig,aid in zip(native['rows'],(110,70,173,110,111,173,112,172,None),strict=True):
        v=f.state.vector;cards=current_deck(e)
        assert list(v[:3])==[orig[k] for k in ('hp','max_hp','gold')]
        assert [(e._source._backend.CARD_IDS[c[0]-1],c[1]) for c in cards]==[(c[1],c[2]) for c in orig['deck']]
        assert [bool(x) for x in v[17:19]]==[q[0]!='Potion Slot' for q in orig['belt']]
        rows.append(dict(page=f.page,original_screen=orig['screen'],next_action=aid,health=list(v[:2]),belt=list(v[17:19]),
                         actions=legal(f),complete=f.policy_mask==f.supported_actions,gaps=f.action_gaps))
        if aid is None:break
        assert aid in legal(f)
        try:f=step(s,f,aid)
        except Exception as exc:
            error=dict(kind=type(exc).__name__,detail=str(exc));break
    campaign.write(HERE/name,dict(source=campaign.sha(src),signature=edition.interface_signature().state_sha256,rows=rows,error=error))
    print(len(rows),error,flush=True)
    return rows,error
if __name__=='__main__':
    import sys
    run(*sys.argv[1:])
