"""Choose a published F48 card before the campfire; retain the physical Catalyst upgrade."""
from .source import HERE,EXISTING,edition,sim,campaign,current
from ...deep_state.historical_routes.current.first import CARD,option_row
def run(target,name):
    g=campaign.read(EXISTING/'full-catalyst.json');moves=g['actions'][:1161]
    e,s,f=sim.at(edition,g['seed'],moves);menu=[]
    def step(a):
        nonlocal f
        assert f.supported_actions[a],(a,f.page)
        menu.append(dict(step=len(moves),a=a,page=f.page))
        moves.append(a);f=sim.step(s,f,a)
    def pick(card):
        return next(i for i in range(110,170) if f.supported_actions[i] and option_row(f.state.vector,i)[0]==1 and CARD[option_row(f.state.vector,i)[1]]==card)
    assert f.page=='CARD_REWARD' and f.state.vector[3]==48
    step(pick(target))
    for a in g['actions'][1162:1169]:
        step(pick('CATALYST') if f.page=='PERMANENT_CARD_GRID' and a!=172 else a)
    assert f.state.vector[3]==50
    campaign.write(HERE/(name+'.json'),dict(source='full-catalyst.json',seed=g['seed'],actions=moves,new_card=target,decisions=menu,end=current(e,f)))
if __name__=='__main__':
    import sys
    run(*sys.argv[1:])
