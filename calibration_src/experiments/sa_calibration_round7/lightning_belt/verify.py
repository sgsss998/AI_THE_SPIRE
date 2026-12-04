"""Independently exercise all six physical choices, with the potion held and after discarding it."""
from pathlib import Path
from .. import city_and_endgame as old, exhausted_and_bottled as edition, campaign
from ..triage import rows
from ..death_family.verify import to,step
from ..wall.verify import legal
from ..bottled_treasure import session as bottles
from ..bottled_treasure.verify import original

HERE=Path(__file__).resolve().parent


def run():
    seed=6813203758410623883
    route=next(r["actions"] for _,r in rows(campaign.RUNS/"discovery-300-v46") if r["seed"]==seed)[:109]
    _,_,prior=to(old,seed,route)
    assert prior.policy_mask is None and 105 not in legal(prior)
    branches=[]
    for drop in (False,True):
        for k in range(6):
            e,s,f=to(edition,seed,route)
            assert f.policy_mask==f.supported_actions and legal(f)==[105,*range(110,116)]
            v=f.state.vector;slots=e._source._elite_skills
            assert slots==e._source._elite_bottle_slots
            loc=slots[k][0];deck=bottles.observer().deck(e._source._env)
            if drop:
                f=step(s,f,105)
                assert f.state.vector[17]==0 and f.policy_mask==f.supported_actions and legal(f)==list(range(110,116))
                assert e._source._elite_skills==slots and f.state.vector[2683:2748]==v[2683:2748]
            g=step(s,f,110+k);w=g.state.vector
            actual=bottles.observer().deck(e._source._env)
            expect=list(deck);expect[loc]=(*expect[loc][:3],True)
            assert list(actual)==expect and w[3114:3118]==(2,0,loc+1,0) and w[:3]==v[:3]
            assert w[17]==(0 if drop else v[17]) and g.page=="COMBAT_REWARD"
            branches.append(dict(discarded=drop,action=110+k,deck_slot=loc,card=int(deck[loc][0]),bottled_position=int(w[3116])))
    native=original()
    campaign.write(HERE/"RESULT.json",dict(seed=seed,prefix=route,old_menu=legal(prior),complete_menu=[105,*range(110,116)],
        original=native,branches=branches))

if __name__=="__main__":run()
