from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from experiments.sa_calibration_round6.reference import read,write,sha
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from ..death_family.verify import to,step
from ..wall.verify import legal
from ..event_results.session import deck,relics
from ..shop_range.followup import effects
from . import candidate,survey,rewards

def cases():
    games={r['seed']:r for r in survey.records()}
    for g in read(survey.HERE/'SOURCES.json'):
        for x in g['rows']:
            if x['page'] in ('CARD_REWARD','COMBAT_REWARD'):yield g['seed'],games[g['seed']]['actions'][:x['i']],x

def run(job):
    seed,prefix,x=job
    def fresh():return to(candidate,seed,prefix)
    e,s,f=fresh();menu=legal(f);full=not f.action_gaps and f.supported_actions==f.policy_mask
    expected=x['expected']
    if not full or menu!=expected:
        return dict(seed=seed,step=len(prefix),unresolved=f.action_gaps,menu=menu,expected=expected,owner=x['owner'])
    out=[]
    for n,a in enumerate(menu):
        if n:e,s,f=fresh()
        v=f.state.vector
        rng=effects.reader().streams(e._source._env)[0] if 70<=a<75 else None
        after=step(s,f,a);w=after.state.vector
        row=v[322+6*(a-110):328+6*(a-110)] if 110<=a<170 else None
        if a==171:assert w[6]==5 and v[:6]==w[:6] and v[12:24]==w[12:24]
        elif a==177:assert after.page=='COMBAT_REWARD' and v[:6]==w[:6]
        elif 105<=a<110:
            expected_belt=list(v[17:22]);expected_belt[a-105]=0;assert tuple(expected_belt)==w[17:22]
        elif 70<=a<75:
            assert v[17+a-70]==effects.BREW and effects.check_brew(v,w,a-70,rng,effects.reader().streams(e._source._env)[0])
        elif row[0]==1:assert deck(w)==deck(v)+((int(row[1]),int(row[2])),)
        elif row[0]==15:assert after.page=='CARD_REWARD'
        elif row[0]==4:assert w[2]-v[2]==row[1]
        elif row[0]==5:assert w[14]==1 and relics(w)==relics(v)
        elif row[0]==2:
            assert relics(w)[:-1]==relics(v) and relics(w)[-1][0]==row[1]
            if row[1]==rewards.COIN:assert w[2]==v[2]+300
        elif row[0]==3:
            belt=list(v[17:22]);j=next((j for j in range(int(v[16])) if not belt[j]),None)
            if j is not None:belt[j]=row[1]
            assert w[17:22]==tuple(belt)
        elif row[0]==14:assert w[1]==v[1]+2
        else:raise AssertionError((a,row))
        out.append(dict(action=a,source=row,hp=w[:2],gold=w[2],belt=w[17:22],relics=relics(w),deck_size=w[22],last=deck(w)[-1],after=after.page))
    return dict(seed=seed,step=len(prefix),page=x['page'],owner=x['owner'],old=x['legal'],menu=menu,branches=out)

def original():
    assert sha(JAR)==RETAIL
    d=dump(('relics.OldCoin',))['relics.OldCoin']['onEquip()V']
    assert any('SIPUSH 300' in x for x in d) and any('gainGold(I)V' in x for x in d)
    return dict(jar=RETAIL,old_coin=d,card_ui=sha(survey.HERE.parent/'reward_options/ORIGINAL.json'),
                original_potion_rng=sha(survey.HERE.parent/'shop_range/followup/ORIGINAL.json'))
def main():
    retail=original()
    with ProcessPoolExecutor(3) as pool:data=list(pool.map(run,cases(),chunksize=1))
    write(survey.HERE/'RESULT.json',dict(original=retail,source=sha(survey.HERE/'rewards.py'),games=data))
    print(len(data),sum(len(r.get('branches',())) for r in data),[(r['seed'],r['step'],r['unresolved']) for r in data if 'unresolved' in r])
if __name__=='__main__':main()
