from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from ...hand_edges.verify import build,probe
from .session import family
from . import candidate

HERE=Path(__file__).resolve().parent

def run():
    original=dump(('powers.CorpseExplosionPower','cards.green.DaggerThrow'))
    blast='\n'.join(original['powers.CorpseExplosionPower']['onDeath()V'])
    assert all(k in blast for k in ('maxHealth','IMUL','THORNS','DamageAllEnemiesAction'))
    throw='\n'.join(next(lines for name,lines in original['cards.green.DaggerThrow'].items() if name.startswith('use(')))
    assert 'DiscardAction' in throw and 'DrawCardAction' in throw
    bird=read(SEARCH/'health/zero-prefix-portfolio-5257878323317610457.json')
    parasite=read(SEARCH/'health/zero-prefix-portfolio-7311000000000000021.json')
    bird_paths=[];discards=[]
    for action in (2,21,170):
        e,s,before=at(candidate,bird['seed'],bird['actions'][:-1])
        v=before.state.vector
        assert (v[994],v[995],v[993+family.STATUS['CORPSE_EXPLOSION']],v[1046])==(9,31,1,96)
        after=step(s,before,bird['actions'][-1])
        assert after.state.vector[1046]==65 and [i for i,b in enumerate(after.supported_actions) if b]==[2,21,170]
        nxt=step(s,after,action)
        bird_paths.append(dict(action=action,page=nxt.page,bird=nxt.state.vector[994],chosen=nxt.state.vector[1046]))
    with TemporaryDirectory() as tmp:
        observe=probe(str(build(Path(tmp))))
        for row in range(4):
            e,s,before=at(candidate,parasite['seed'],parasite['actions'][:-1])
            card=int(before.state.vector[1253]);assert 'Dagger Throw'==e._source._backend.CARD_IDS[card-1]
            f=step(s,before,parasite['actions'][-1]);hand,_=observe.cards(e._source._env,f.engine_steps)
            assert (f.state.vector[994],f.state.vector[1046])==(0,20) and [i for i,b in enumerate(f.supported_actions) if b]==[110,111,112,113]
            picked=step(s,f,110+row);nxt=step(s,picked,172) if picked.supported_actions[172] else picked
            remaining,_=observe.cards(e._source._env,nxt.engine_steps)
            assert [c[1] for c in remaining]==[c[1] for i,c in enumerate(hand) if i!=row]
            assert nxt.state.vector[1046]==20
            discards.append(dict(action=110+row,card=e._source._backend.CARD_IDS[hand[row][0]-1],uid=hand[row][1],
                                 next_actions=[i for i,b in enumerate(nxt.supported_actions) if b]))
    write(HERE/'RESULT.json',dict(original_jar=RETAIL,bird_max=31,chosen_hp=[96,65],bird_actions=bird_paths,
                                 held_cards=discards,seed_bird=bird['seed'],seed_shell=parasite['seed']))

if __name__=='__main__':run()
