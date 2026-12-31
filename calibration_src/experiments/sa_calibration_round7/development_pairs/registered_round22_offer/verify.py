"""Check discarding or drinking the other potion against complete original menu transitions."""
import gzip,json
from pathlib import Path
from ..registered_round22_original import original,model
from ..registered_round20_effects.model import horn
from . import edition,controls
from .session import offer

HERE=Path(__file__).resolve().parent
def run():
    files=original.native.previous.campaign.files
    path=original.HERE.parent/'registered_slime_and_purge_effects/originals/22.json.gz'
    route=json.load(gzip.open(path))
    journal=original.native.archive(22)/'ACTIONS.jsonl'
    row=json.loads(journal.read_bytes().splitlines()[233])
    cases=[]
    for name,action in [('discard_potion',105),('use_potion',70)]:
        source=(HERE if name=='use_potion' else original.HERE)/f'ORIGINAL_{name}.json.gz';doc=json.load(gzip.open(source))
        assert doc['status']=='settled' and doc['prefix']==233 and doc['journal']==files.sha(journal)
        assert int(doc['seed'])%(1<<64)==route['seed']
        e=edition.make_engine();s=edition.make_session(e);f=s.reset(route['seed'])
        for r in route['rows'][:233]:
            if r['public_action'] is not None:f=model.step(s,f,r['public_action'])
        states=doc['states']
        before,during,after=(x['raw']['game_state'] for x in states)
        assert before['screen_type']==during['screen_type']=='CARD_REWARD'
        assert before['screen_state']==during['screen_state']
        assert before['combat_state']==during['combat_state'] and before['potions'][0]['id']=='ColorlessPotion'
        assert all(x['id']=='Potion Slot' for x in during['potions'])
        assert controls.binding(f,e,dict(row,before=dict(raw=states[0]['raw'])))=={70:'potion use 0',105:'potion discard 0'}
        assert not edition.checks.audit_frame(f)
        assert [j for j,on in enumerate(f.policy_mask) if on]==[70,105,110,111,112,177]
        mid=model.step(s,f,action)
        assert not edition.checks.audit_transition(f,action,mid) and not edition.checks.audit_frame(mid)
        assert {j for j,v in enumerate(mid.policy_mask) if v}=={110,111,112,177}
        assert mid.offer_phase==('queued' if action==70 else 'discarded') and mid.state.vector[17:19]==(0,0)
        queued=[v for v in mid.state.vector[offer.START:offer.START+50] if v]
        assert queued==([int(f.state.vector[17])*6] if action==70 else [])
        end=model.step(s,mid,110)
        assert not edition.checks.audit_transition(mid,110,end) and not edition.checks.audit_frame(end)
        assert after['screen_type']==('CARD_REWARD' if action==70 else 'NONE')
        hand=after['combat_state']['hand']
        assert [x['uuid'] for x in hand[:-1]]==[x['uuid'] for x in before['combat_state']['hand']] and hand[-1]['id']=='Backflip'
        cards=horn.cards(horn.backend(e._source._env))[0]
        assert [(e._source._backend.CARD_IDS[c[0]-1],c[2],c[4]) for c in cards]==[(c['id'],c['upgrades'],c['cost']) for c in hand]
        shown=[]
        if action==70:
            shown=[x['id'] for x in after['screen_state']['cards']]
            assert list(offer.faces(e,end,'COLORLESS'))==shown and {j for j,k in enumerate(end.policy_mask) if k}=={110,111,112}
        else:assert not end.offer_phase and end.supported_actions[170]
        cases.append(dict(action=action,original=files.sha(source),initial=[c['id'] for c in before['screen_state']['cards']],
                          first_chosen=hand[-1]['id'],second=shown,queued=queued))
    files.write(HERE/'VERIFIED.json',dict(signature=edition.interface_signature().state_sha256,journal=files.sha(journal),cases=cases))
    print([(c['action'],c['second']) for c in cases],flush=True)
if __name__=='__main__':run()
