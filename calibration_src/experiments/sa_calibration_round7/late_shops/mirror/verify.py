from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import read,write
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from .. import survey
from ...wall.verify import step,legal
from . import candidate,session as mech
def jobs(label,file):
    games={r['seed']:r for r in survey.all_gap_rows(label)}
    for game in read(survey.HERE/file):
        for c in game.get('shops',game.get('cases')):
            for d in c.get('missing',[dict(action=a,slot=b,kind=int(k),item=n,price=int(p)) for a,b,k,n,p in c.get('missing_affordable',[])]):
                if d['item']=='DOLLYS_MIRROR':yield games[game['seed']],c,d
def exercise(data):
    r,c,d=data;e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(r['seed'])
    for a in r['actions'][:c['step']]:f=step(s,f,a)
    v=e._inner._parent.state.vector;item=dict(seed=r['seed'],step=c['step'],price=d['price'],public=d['action'],offered=d['action'] in legal(f))
    if not item['offered']:return item
    cards=mech.observer().deck(e._source._env);f=step(s,f,d['action'])
    assert f.page=='SHOP_MIRROR_SELECT' and all(i in legal(f) for i in range(110,110+len(cards)))
    belt=f.state.vector[17:17+int(f.state.vector[16])]
    drop=next((105+j for j,pot in enumerate(belt) if pot and 105+j in legal(f)),None)
    if drop is not None:
        f=step(s,f,drop);assert f.page=='SHOP_MIRROR_SELECT' and f.state.vector[17+drop-105]==0
    flags=f.policy_mask is not None;idx=c['step']%len(cards);new=step(s,f,110+idx)
    assert new.page=='SHOP_SCREEN' and list(mech.observer().deck(e._source._env))==list(cards)+[(*cards[idx][:3],False)]
    assert new.state.vector[2]==v[2]-d['price']
    return dict(item,physical_count=len(cards),chosen=idx+1,face=cards[idx],discard=drop,menu_complete=flags,returned=new.page)
if __name__=='__main__':
    items=[*jobs('discovery-mix-1000-v46','EXTENDED_BASELINE.json'),*jobs('discovery-late-10000-v39','THROUGH_PRICE.json')]
    with ProcessPoolExecutor(2) as pool:out=list(pool.map(exercise,items))
    methods=dump(('relics.DollysMirror',))['relics.DollysMirror'];op=methods['onEquip()V'];finish=methods['update()V']
    assert any('masterDeck' in l for l in op) and any('GridCardSelectScreen.open' in l for l in op) and any('makeStatEquivalentCopy' in l for l in finish)
    write(survey.HERE/'mirror/BRANCHES.json',dict(jar=RETAIL,original={'open':op,'finish':finish},cases=out));print(len(out),sum(x['offered'] for x in out))
