from pathlib import Path
from ..discovery_boundaries import classify as data,edition as parent
from ..following_combat.capture import replay,step
from ... import campaign
from . import session

HERE=Path(__file__).parent
def cases():
    earlier=campaign.read(data.HERE/'ROUTES.json')['cases']
    for index in (908,1385,1263):
        case=campaign.read(data.HERE/f'case-{index}.json')
        if index==1263:
            inputs=next(i['inputs'] for i in earlier if i['index']==index)
        else:inputs=case['actions']
        yield index,case['job'],inputs

def run():
    group=[]
    for index,job,inputs in cases():
        e,s,f=replay(parent,job,inputs)
        assert f.page=='GRID_UNVERIFIED' and not any(f.supported_actions)
        cards=session.current_deck(e);names=e._source._backend.CARD_IDS
        slots=session.positions(e,f,e._raw,cards,8)
        print(index,len(inputs),f.state.vector[:6],slots,flush=True)
        assert slots
        group.append(dict(index=index,seed=job['seed'],actions=inputs,job=job,old_gaps=f.action_gaps,
                          resources=f.state.vector[:3],slots=slots,relics=f.state.vector[32:112],bottle_refs=f.state.vector[3114:3118],
                          cards=[dict(native=names[c-1],wire=c,level=l,misc=m,bottled=bool(b)) for c,l,m,b in cards]))
    campaign.write(HERE/'DECKS.json',group)
if __name__=='__main__':run()
