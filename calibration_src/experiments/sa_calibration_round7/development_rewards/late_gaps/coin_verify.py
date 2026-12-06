from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import write,sha
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from ...event_results.session import deck,relics
from ...grids.verify import step
from ...deep_state.gremlin_leader.verify import at
from ..encounters.verify import menu
from ..encounters.survey import cases
from . import late_build
from .survey import HERE
COIN,SMOKE=4702356537067780413,1772764454321233375
def original():
    assert sha(JAR)==RETAIL
    c='relics.StoneCalendar';o='relics.OldCoin';p='potions.SmokeBomb'
    d=dump((c,o,p))
    reset=d[c]['onVictory()V'];assert any('ICONST_M1' in s for s in reset) and any('.counter:I' in s for s in reset)
    credit=d[o]['onEquip()V'];assert any('SIPUSH 300' in s for s in credit) and any('gainGold' in s for s in credit)
    escape=next(ls for k,ls in d[p].items() if k.startswith('use('))
    assert any('AbstractPlayer.escapeTimer' in s for s in escape)
    return dict(jar=RETAIL,victory=reset,purse=credit,escape=escape)
def run(task):
    seed,labels=task;r=next(r for _,r in cases() if r['seed']==seed)
    e,s,f=at(late_build,seed,r['actions']);v=f.state.vector;rows=[]
    if seed==SMOKE:assert menu(f)=={'leave':171}
    for k in labels+['leave']:
        a=menu(f)[k];b=f.state.vector;row=b[322+6*(a-110):328+6*(a-110)] if 110<=a<170 else ()
        assert not f.action_gaps and f.supported_actions==f.policy_mask
        f=step(s,f,a);w=f.state.vector
        assert w[2]==b[2]+(300 if k=='relic155' else row[1] if k=='gold' else 0)
        if k=='relic155':assert relics(w)==relics(b)+((155,0),)
        if k.startswith('card'):assert deck(w)==deck(b)+((row[1],row[2]),)
        if k=='leave':assert w[6]==5
        rows.append(dict(op=k,action=a,amount=w[2],deck=w[22],page=f.page))
    return dict(seed=seed,prefix=len(r['actions']),start=v[:26],steps=rows)
def specs():
    yield SMOKE,[]
    for path in ([],['gold'],['relic155'],['potion'],['show0','back'],['relic155','gold'],['gold','relic155'],['discard0','potion']):yield COIN,path
    for j in range(3):yield COIN,['potion','gold','relic155','show0','card'+str(j)]
if __name__=='__main__':
    with ProcessPoolExecutor(3) as p:data=list(p.map(run,specs()))
    write(HERE/'COIN_SMOKE.json',dict(code=sha(HERE/'coin_escape.py'),retail=original(),branches=data));print(len(data),sum(len(r['steps']) for r in data))
