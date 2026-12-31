from pathlib import Path
from ..following_combat.capture import replay,step
from ..combined_hand_and_sear import edition
from ..gremlin_thieves.probe import snapshot
from ... import campaign
HERE=Path(__file__).resolve().parent

def run():
    old=HERE.parent/'death_causes/cases/6830.json'
    case=campaign.read(old);idx=case['physical_history'][0]['step']-1
    e,s,f=replay(edition,case['job'],case['prefix'][:idx])
    before=snapshot(e,f);a=case['prefix'][idx];assert a==26
    names=e._source._backend.CARD_IDS
    piles=[[[names[c[0]-1],*c[1:]] for c in g] for g in before['piles']]
    assert piles[0][6][0]=='Eviscerate'
    states=[]
    for action in case['prefix'][idx:]:
        f=step(s,f,action);z=snapshot(e,f);states.append(dict(action=action,actors=z['rows']['rows'],turn=z['rows']['turn'],gaps=f.action_gaps))
    campaign.write(HERE/'SOURCE.json',dict(job=case['job'],prefix=case['prefix'][:idx],source=campaign.sha(old),piles=piles,
        actors=before['rows']['rows'],player=before['player'],resources=before['cash_hp'],belt=before['belt'],relics=before['relics'],states=states))
    print(before['rows']['rows'],before['player'],before['cash_hp'],states[0],flush=True)
if __name__=='__main__':run()
