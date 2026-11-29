"""Replay one alternative camp on the 3-key route, then verify each proposed combat choice normally."""
from pathlib import Path
from functools import lru_cache,partial
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..three_key_endgame import dream_edition as edition
from ..three_key_endgame.source import sim,campaign,current,search,second,panache_search,HERE as OLD
from ...deep_state.historical_routes.current.first import CARD,option_row
HERE=Path(__file__).resolve().parent
def camp(name,out):
    g=campaign.read(OLD/'cloak-opening.json');moves=g['actions'][:1164];e,s,f=sim.at(edition,g['seed'],moves)
    def step(a):
        nonlocal f
        assert f.supported_actions[a],(a,f.page)
        moves.append(a);f=sim.step(s,f,a)
    assert f.state.vector[3]==49
    code=0 if name=='REST' else 1
    step(next(i for i in range(110,118) if f.supported_actions[i] and option_row(f.state.vector,i)[:2]==(10,code)))
    if code:
        step(next(i for i in range(110,170) if f.supported_actions[i] and option_row(f.state.vector,i)[0]==1 and CARD[option_row(f.state.vector,i)[1]]==name and not option_row(f.state.vector,i)[2]))
        step(172)
    while f.state.vector[6]!=5:step(171)
    step(110);assert f.state.vector[3]==50
    campaign.write(HERE/(out+'.json'),dict(seed=g['seed'],source='three_key_endgame/cloak-opening.json',campfire=name,actions=moves,end=current(e,f)))
def fight(src,name,boss,salt):
    support=second if boss=='twins' else panache_search
    scoring=support.metrics if boss=='twins' else support.scoring
    p=partial(_local_dependencies(search.plan,metrics=scoring),victory_budget=20)
    return _local_dependencies(search.run,compiler=lru_cache(maxsize=1)(support.compiler),plan=p,HERE_OUT=HERE,candidate=edition,read=campaign.read)(src,name,None,[],360,32,5,salt)
if __name__=='__main__':
    import sys
    target=sys.argv[1];name='camp-'+target.lower()
    camp(target,name);fight(name+'.json',name+'-first','awakened',67)
    g=campaign.read(HERE/(name+'-first.json'))
    if g['end']['floor']==51 and not g['end']['done']:fight(name+'-first.json',name+'-twins','twins',49)
