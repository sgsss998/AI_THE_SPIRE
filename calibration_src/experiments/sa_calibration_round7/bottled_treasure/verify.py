from pathlib import Path
import gzip,json
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.sa_calibration_round6.reference import sha,write
from ..death_family.verify import to,step
from ..wall.verify import legal
from ..treasure_claims.verify import options
from ..event_results.session import deck,relics
from . import session,candidate

HERE=Path(__file__).resolve().parent
def case():
    d=HERE.parent/'runs/discovery-300-v34'
    return next(r for p in d.glob('shard-*.gz') for r in map(json.loads,gzip.open(p,'rt')) if r['seed']==7320606567230668575)
def original():
    assert sha(JAR)==RETAIL
    ds=dump(tuple('relics.Bottled'+x for x in ('Flame','Lightning','Tornado')))
    proofs={}
    for n,d in ds.items():
        t,mark={'relics.BottledFlame':('getAttacks','inBottleFlame'),'relics.BottledLightning':('getSkills','inBottleLightning'),'relics.BottledTornado':('getPowers','inBottleTornado')}[n]
        equip=d['onEquip()V'];update=d['update()V'];assert t in str(equip) and mark in str(update) and 'selectedCards' in str(update)
        proofs[n]=[x for x in equip+update if any(tag in x for tag in (t,mark,'selectedCards','GridCardSelectScreen.open'))]
    return dict(jar=RETAIL,steps=proofs)

def check(target=None):
    r=case()
    def fresh():return to(candidate,r['seed'],r['actions'])
    e,s,f=fresh();opts=options(f);assert set(opts)=={2,5} and not f.action_gaps and 105 in legal(f)
    old=f.state.vector
    for option in (171,opts[5]):
        e,s,f=fresh();f=step(s,f,option)
        if option!=171:
            assert f.state.vector[14]==1 and relics(f.state.vector)==relics(old) and 2 not in options(f)
            f=step(s,f,171)
        assert f.state.vector[6]==5
    e,s,f=fresh();grid=step(s,f,options(f)[2]);assert grid.page==session.PAGE and not grid.action_gaps
    allcards=session.observer().deck(e._source._env);names=e._source._backend.CARD_IDS
    slots=tuple(j for j,i in e._source._treasure_bottle_rows)
    assert list(slots)==[i for i,c in reversed(list(enumerate(allcards))) if session.CARD_TYPES[str(c[0]-1)]=='SKILL' and not c[3]]
    records=[]
    for j,pos in enumerate(slots):
        if target is not None and j!=target:continue
        e,s,f=fresh();f=step(s,f,options(f)[2])
        assert legal(f)==[105,*list(range(110,110+len(slots)))]
        if j==0:f=step(s,f,105);assert f.state.vector[17]==0 and f.page==session.PAGE and not f.action_gaps
        v=f.state.vector
        assert v[2684+j]==203+pos and v[323+6*j]==allcards[pos][0]
        f=step(s,f,110+j);w=f.state.vector
        assert f.page=='COMBAT_REWARD' and not f.action_gaps and w[14]==0 and w[3114:3118]==(2,0,pos+1,0)
        assert [i for i,c in enumerate(session.observer().deck(e._source._env)) if c[3]]==[pos]
        assert deck(w)==deck(old) and options(f)=={};f=step(s,f,171)
        assert f.state.vector[6]==5 and f.state.vector[3116]==pos+1
        records.append(dict(option=j,permanent_position=pos,name=names[allcards[pos][0]-1],upgrade=allcards[pos][1],discarded=j==0,map=True))
    return dict(seed=r['seed'],prefix=len(r['actions']),targets=records,key_instead=True,leave_without_loot=True)
if __name__=='__main__':write(HERE/'RESULT.json',dict(original=original(),case=check(),source=sha(HERE/'session.py')))
