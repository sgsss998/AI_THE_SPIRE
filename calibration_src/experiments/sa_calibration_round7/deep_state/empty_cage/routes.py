from ..endgame_search.tournament import HERE,read,write,follow,replay
from ..endgame_search.compact import build
from ..endgame_search.keys import prefer
from ..shape_parties import candidate as edition
def run():
    for source in ('act_three_routes/r111-m110','keys_city/r112-m112'):
        q=read(HERE/(source+'.json'))
        for treatment in ('weakest','last'):
            fallback=prefer(build('swap_poison'));picked=[]
            def choose(f,legal):
                if f.page=='BOSS_EMPTY_CAGE_GRID':
                    options=[a for a in legal if 110<=a<170 and a not in picked]
                    if treatment=='weakest':
                        # Prefer a basic Strike from Act I, then Reflex at a small discard count.
                        names=__import__('experiments.sa_calibration_round7.deep_state.natural.opening_portfolio',fromlist=['CARD']).CARD
                        aid=min(options,key=lambda x:({'STRIKE_G':0,'REFLEX':1,'DEFEND_G':2}.get(names.get(int(f.state.vector[323+6*(x-110)])),3),x))
                    else:aid=options[-1]
                    picked.append(aid);return aid
                return fallback(f,legal)
            r=follow(q['seed'],-148,0,edition=edition,explicit_actions=q['actions'],opening_record={},flavor=62,defensive=True,commit_choices=True,boss_style=6,planned_rooms=choose)
            r['independent_replay']=replay(r);write(HERE/'early_keys'/f'cage-{q["seed"]}-{treatment}.json',r);print(q['seed'],picked,r['peak'],r['end']['scene'],r['end']['hp'],flush=True)
if __name__=='__main__':run()
