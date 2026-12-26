from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ...hand_edges.verify import build,probe
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from . import candidate as ed
HERE=Path(__file__).resolve().parent

def run():
    q=read(SEARCH/'boss_inputs/three-keys-with-orbs-source-340-20.json')
    captured=read(HERE.parents[1]/'hand_edges/RESULT.json')
    ops='\n'.join(dump(('actions.unique.SetupAction',))['actions.unique.SetupAction']['update()V'])
    assert 'CardGroup.moveToDeck' in ops and 'AbstractCard.freeToPlayOnce' in ops
    cases=[]
    with TemporaryDirectory() as tmp:
        p=probe(str(build(Path(tmp))))
        for a in range(110,114):
            e,s,f=at(ed,q['seed'],q['actions']);before,draw=p.cards(e._source._env,f.engine_steps)
            assert f.page=='SETUP_HAND' and f.state.vector[1770]==1 and f.state.vector[12:15]==(1,1,1)
            assert [j for j,b in enumerate(f.supported_actions) if b]==list(range(110,114))
            j=a-110;marked=step(s,f,a);assert marked.state.vector[28]==1
            commit=step(s,marked,172);hand,stack=p.cards(e._source._env,commit.engine_steps)
            card=list(before[j]);card[5]=int(bool(card[5] or card[3]>0))
            assert hand==before[:j]+before[j+1:] and stack==draw+[card] and commit.state.vector[1770]==1
            assert commit.state.vector[3118:3121]==(card[0],card[2],2)
            cases.append(dict(action=a,card=e._source._backend.CARD_IDS[card[0]-1],uid=card[1],confirmed_draw_top=stack[-1][1],free=card[5]))
    write(HERE/'RESULT.json',dict(game_jar=RETAIL,seed=q['seed'],prefix=len(q['actions']),seen_monsters=1,physical_placements=cases,
                                original_evidence='hand_edges/RESULT.json and original SetupAction.update'))
if __name__=='__main__':run()
