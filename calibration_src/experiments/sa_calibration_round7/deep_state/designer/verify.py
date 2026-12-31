from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from ...episode import option_row
from . import candidate
from .session import grid

HERE=Path(__file__).resolve().parent

def run():
    q=read(SEARCH/'health/champ-f38-110.json')
    original=dump(('events.shrines.Designer',))['events.shrines.Designer']
    options=original['buttonEffect(I)V']
    assert any('adjustmentUpgradesOne:Z' in x for x in options) and any('getUpgradableCards()' in x for x in options)
    assert any('cleanUpRemovesCards:Z' in x for x in options) and any('getGroupWithoutBottledCards' in x for x in options)
    paths=[]
    for pick in (110,114,115,123):
        e,s,f=at(candidate,q['seed'],q['actions'][:-1])
        assert [option_row(f.state.vector,i)[:2] for i in (110,111,112,113)]==[(8,0),(8,3),(8,4),(8,5)]
        before=grid.current_deck(e);assert len(before)==33 and any(c[3] for c in before)
        g=step(s,f,110);assert len(e._r7_picker.positions)==19 and g.state.vector[2]==f.state.vector[2]-50
        slots=e._r7_picker.positions;assert [int(u)-203 for u in g.state.vector[2684:2703]]==list(slots)
        preview=step(s,g,pick);back=step(s,preview,173)
        assert back.state.vector==g.state.vector and grid.current_deck(e)==before
        result=step(s,step(s,back,pick),172);pos=slots[pick-110];card=before[pos]
        assert grid.current_deck(e)==before[:pos]+((card[0],card[1]+1,*card[2:]),)+before[pos+1:]
        out=step(s,result,110);assert out.state.vector[6]==5 and out.state.vector[:3]==(34,71,66)
        paths.append(dict(pick=pick,position=pos,card=e._source._backend.CARD_IDS[card[0]-1],bottled=card[3]))
    write(HERE/'RESULT.json',dict(seed=q['seed'],prefix=len(q['actions']),retail=RETAIL,expected_native_ids=[0,3,4,5],
                                 eligible=19,cases=paths,paid_upgrade=50))

if __name__=='__main__':run()
