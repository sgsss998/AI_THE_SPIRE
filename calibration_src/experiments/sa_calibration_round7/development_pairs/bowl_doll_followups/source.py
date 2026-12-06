from pathlib import Path
from ..ectoplasm_elite_claims import source as previous
from ..joint_discovery_replay import edition as parent
from ..following_combat.capture import replay,step,legal
from ...event_results.session import deck,relics
from ...shop_range.audit import REL,POT
from ..elite_modifiers.paired_orders import POTIONS
from ..reward_cohort.original import relic_class
from ...development_rewards.encounters import chests
from ... import campaign
HERE=Path(__file__).resolve().parent
SOURCE=previous.HERE/'SUCCESSORS.json'
def retained(i):
    return next(r for r in campaign.read(SOURCE) if r['index']==i)
def at(i,module=parent):
    r=retained(i);return replay(module,r['job'],r['actions'])
def capture(i):
    r=retained(i);e,s,f=replay(parent,r['job'],r['actions'][:-1]);prior=f;before=e._raw.raw_base
    a=r['actions'][-1];f=step(s,f,a);raw=e._raw.raw_base
    assert f.page=='REWARD_UNVERIFIED' and not any(f.supported_actions) and e._raw.packet_sha256==r['packet']
    names=e._source._backend.CARD_IDS
    rows=[list(map(int,raw[k:k+6])) for k in range(322,706,6) if raw[k]]
    held=[[REL[k],n] for k,n in relics(raw)]
    payload=dict(edition=parent.interface_signature().state_sha256,index=i,job=r['job'],prefix=r['actions'],
       packet=e._raw.packet_sha256,source_capture=campaign.sha(SOURCE),previous_page=prior.page,previous_action=a,previous_stats=list(before[:26]),
       previous_relics=[[REL[k],n] for k,n in relics(before)],stats=list(raw[:5]),keys=list(raw[12:15]),
       held=held,belt=[POTIONS.get(v) for v in raw[17:17+int(raw[16])]],deck=[[names[int(k)-1],u] for k,u in deck(raw)],
       offers=rows,actual_cards=[[names[x[1]-1],x[2]] for x in rows if x[0]==1],relic_classes=[[relic_class(n),v] for n,v in held],
       reward_potion=next((POTIONS[x[1]] for x in rows if x[0]==3),None),chest_opened=chests.opened(prior,f))
    campaign.write(HERE/f'CASE_{i}.json',payload)
    print(i,prior.page,payload['previous_relics'],payload['held'],payload['reward_potion'],payload['chest_opened'],flush=True)
if __name__=='__main__':
    for n in (5965,7039):capture(n)
