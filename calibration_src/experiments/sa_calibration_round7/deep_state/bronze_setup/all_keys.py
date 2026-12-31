from ..endgame_search.tournament import HERE,read,write,at,solver,follow,replay
from .physical import replay_battle
from ..endgame_search.early_keys import prefer
from ..ecto_boss import candidate as ed
def run():
    q=read(HERE/'early_keys/recall-city-boss.json');p=q['actions'][:436];e,s,f=at(ed,q['seed'],p);h=solver()
    for variant in (20,30):
        res=h.plan(e._source._env,340,variant);moves=replay_battle(ed,q['seed'],p,res['moves'],h)
        print(variant,res['remaining'],len(moves or []),flush=True)
        if moves and res['win']:
            r=follow(q['seed'],-155,0,edition=ed,explicit_actions=moves,opening_record={},flavor=62,defensive=True,commit_choices=True,boss_style=6,planned_rooms=prefer(None))
            r['independent_replay']=replay(r);write(HERE/'early_keys'/f'all-keys-boss-win-{variant}.json',r);print(r['peak'],r['end'],flush=True);return
if __name__=='__main__':run()
