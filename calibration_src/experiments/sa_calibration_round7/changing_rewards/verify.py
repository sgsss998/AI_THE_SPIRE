"""Original Java and both previously failing natural inputs; exercise all outstanding awards."""
import json
import sqlite3
from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import RETAIL,JAR,dump
from experiments.sa_calibration_round6.reference import sha
from .. import campaign,timed_library,timed_payment
from ..wall.verify import legal
from ..death_family.verify import to,step
from ..development_rewards.encounters import session as room
from . import session as rules

HERE=Path(__file__).resolve().parent
SEEDS=(1053995961367044200,6179986520354738407)

def inputs():
    file=HERE/'INPUTS.json'
    if file.exists():return json.loads(file.read_text())
    with sqlite3.connect('file:'+str(campaign.RUNS/'discovery-mix-10000-v57/progress.sqlite3')+'?mode=ro',uri=True) as db:
        rows={r['seed']:r for line, in db.execute('select data from episodes') if (r:=json.loads(line))['seed'] in SEEDS}
    ans=[dict(seed=k,route=rows[k]['actions'],error=rows[k]['exception'],action=rows[k]['stop']['action']) for k in SEEDS]
    campaign.write(file,ans)
    return ans

def native():
    assert sha(JAR)==RETAIL
    classes=('screens.CardRewardScreen','ui.buttons.SingingBowlButton','characters.AbstractPlayer')
    methods=dump(classes)
    rows={}
    for cls,key,terms in [(classes[0],'reopen()V',('Singing Bowl','SingingBowlButton.show')),
             (classes[0],'open(Ljava/util/ArrayList;Lcom/megacrit/cardcrawl/rewards/RewardItem;Ljava/lang/String;)V',('Singing Bowl','SingingBowlButton.show')),
             (classes[1],'onClick()V',('ICONST_2','increaseMaxHp','ArrayList.remove')),
             (classes[2],'gainGold(I)V',('Ectoplasm','RETURN'))]:
        lines=methods[cls][key]
        assert all(any(t in s for s in lines) for t in terms),(cls,key,lines)
        rows[cls+'.'+key]=[s for s in lines if any(t in s for t in terms)]
    return dict(original_jar=RETAIL,methods=rows)

def check(row):
    seed=row['seed'];is_bowl=seed==SEEDS[0]
    _,s,bad=to(timed_library,seed,row['route'])
    try:step(s,bad,row['action'])
    except Exception as err:assert type(err).__name__+': '+str(err)==row['error']
    else:raise AssertionError('The historical failure did not reproduce')
    branches=[]
    for pick in ['leave','back','card0','card1','card2',*(['hp','prior_card'] if is_bowl else ['relic'])]:
        e,s,f=to(timed_payment,seed,row['route']);v=f.state.vector
        assert f.policy_mask==f.supported_actions and row['action'] in legal(f)
        if pick=='prior_card':
            f=step(s,f,111);f=step(s,f,110);f=step(s,f,110)
            assert rules.cards.BOWL in dict(room.game.relics(f.state.vector)) and legal(f)==[171]
        else:
            f=step(s,f,row['action'])
            assert f.state.vector[:3]==v[:3]
            if is_bowl:
                assert rules.cards.BOWL in dict(room.game.relics(f.state.vector))
                open_action=110
            else:
                assert legal(f)==[110,111,171]
                open_action=111
            if pick=='relic':
                f=step(s,f,110)
                assert room.game.relic_id('ODD_MUSHROOM') in dict(room.game.relics(f.state.vector))
            elif pick!='leave':
                f=step(s,f,open_action)
                assert legal(f)==([110,111,112,113,177] if is_bowl else [110,111,112,177])
                assert f.policy_mask==f.supported_actions
                if pick=='back':f=step(s,f,177)
                elif pick=='hp':
                    f=step(s,f,113)
                    assert f.state.vector[:2]==(v[0]+2,v[1]+2) and room.game.deck(v)==room.game.deck(f.state.vector)
                else:
                    i=int(pick[-1]);b=322+6*i;face=f.state.vector[b+1:b+3]
                    f=step(s,f,110+i)
                    assert room.game.deck(f.state.vector)==room.game.deck(v)+(face,)
        assert f.policy_mask==f.supported_actions
        f=step(s,f,171)
        assert f.state.vector[6]==5 and legal(f)
        branches.append(dict(choice=pick,hp=f.state.vector[0],max_hp=f.state.vector[1],gold=f.state.vector[2],deck_size=f.state.vector[22]))
    return dict(seed=seed,error_before=row['error'],choices=branches)

if __name__=='__main__':
    evidence=native()
    out=[check(r) for r in inputs()]
    campaign.write(HERE/'RESULT.json',dict(cases=out,original=evidence))
    print([len(r['choices']) for r in out])
