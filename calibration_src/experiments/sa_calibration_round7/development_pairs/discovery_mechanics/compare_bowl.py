"""Compare all observed original choices and persistent resources after each controlled move."""
from . import edition, survey
from ...event_results.session import relics,deck
from ...background_native.offscreen_probe import RETAIL
import re

def norm(text):
    return re.sub('[^a-z0-9]','',text.lower())
def compare(name):
    source=survey.HERE/f'RETAIL_{name}.json'
    case=survey.campaign.read(source)
    observed=survey.campaign.read(survey.HERE/'976.json'); job=observed['job']; process=job['process_rng']
    assert case['source']==RETAIL and case['status']=='settled' and case['seed']==job['seed']
    e=edition.make_engine(process_words=process['initial_words'],purchase_sound=process['shop_pitch'])
    s=edition.make_session(e);f=s.reset(job['seed'])
    for a in observed['actions']:f=survey.step(s,f,a)
    before=f.state.vector
    key=False;proof=[]
    for row in case['rows']:
        actions={}
        v=f.state.vector;ids=e._source._backend.CARD_IDS
        for aid in survey.legal(f):
            if not 110<=aid<170:continue
            k=322+6*(aid-110)
            label=ids[int(v[k+1])-1].lower() if v[k]==1 else {2:'relic',5:'emerald_key',14:'bowl',15:'card'}[v[k]]
            actions[label]=aid
        assert f.policy_mask==f.supported_actions and not f.action_gaps
        fields=dict(screen=(row['screen'],f.page),floor=(row['floor'],int(v[3])),
                    wallet_and_health=([row['hp'],row['max_hp'],row['gold']],list(v[:3])),
                    rewards=(row['options'],list(actions)),deck=(row['deck'],[[ids[i-1],u] for i,u in deck(v)]),
                    carried_relics=([norm(x) for x in row['relics']],[norm(survey.REL[i]) for i,_ in relics(v)]),
                    claimed_key=(key,bool(v[13])))
        diff={k:x for k,x in fields.items() if x[0]!=x[1]}
        assert not diff,(name,len(proof),diff)
        original=row.get('selected')
        proof.append(dict(choice=original,model_action=actions.get(original),checked=list(fields),hp=v[:3],menu=list(actions)))
        if original:
            assert row['sent']=='choose '+str(row['options'].index(original))
            f=survey.step(s,f,actions[original])
            key|=original=='emerald_key'
    return dict(original=survey.campaign.sha(source),states=proof)
def run():
    pairs={name:compare(name) for name in ('health','card','key')}
    survey.campaign.write(survey.HERE/'ELITE_COMPARISON.json',dict(signature=edition.interface_signature().state_sha256,original=RETAIL,
                          cases=pairs,fields=sum(len(r['checked']) for c in pairs.values() for r in c['states'])))
    print({k:len(v['states']) for k,v in pairs.items()})
if __name__=='__main__':run()
