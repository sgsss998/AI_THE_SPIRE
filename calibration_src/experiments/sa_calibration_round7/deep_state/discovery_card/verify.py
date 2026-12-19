from pathlib import Path
from ..gremlin_leader.verify import at,step
from ..natural.run import read,write,follow,replay
from . import candidate
from experiments.sa_calibration_round3.fresh.replay import model
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
HERE=Path(__file__).resolve().parent
def run():
    r=read(HERE.parent/'gremlin_summons/bird-floor31.json');seed=r['seed'];line=r['actions'];out=[]
    classes=dump(('cards.colorless.Discovery','actions.unique.DiscoveryAction'))
    constructor=classes['actions.unique.DiscoveryAction']['<init>()V'];update=classes['actions.unique.DiscoveryAction']['update()V']
    assert 'DiscoveryAction.<init>()V' in ''.join(next(x for k,x in classes['cards.colorless.Discovery'].items() if k.startswith('use(')))
    assert 'ACONST_NULL' in ''.join(constructor) and 'CardRewardScreen.customCombatOpen' in ''.join(update) and 'AbstractCard.setCostForTurn' in ''.join(update)
    old=at(candidate.base,seed,line)[2];assert not any(old.supported_actions)
    for aid in (110,111,112):
        e,s,f=at(candidate,seed,line);b=model(f,e);assert [i for i,v in enumerate(f.supported_actions) if v]==[110,111,112]
        names=[e._source._backend.CARD_IDS[int(f.state.vector[323+6*j])-1] for j in range(3)]
        nxt=step(s,f,aid);a=model(nxt,e);assert a['hand']==b['hand']+[[names[aid-110],0]] and a['hand_cost_playable_target'][-1][0]==0
        q=follow(seed,-60,0,edition=candidate,flavor=34,explicit_actions=line+[aid],commit_choices=True);q['independent_replay']=replay(q)
        write(HERE/(str(aid)+'.json'),q);out.append(dict(aid=aid,card=names[aid-110],after_hand=a['hand'],peak=q['peak'],steps=len(q['actions']),end=q['end']))
        print(out[-1],flush=True)
    write(HERE/'RESULT.json',dict(seed=seed,prefix=len(line),raw_offers=names,retail_sha=RETAIL,branches=out))
if __name__=='__main__':run()
