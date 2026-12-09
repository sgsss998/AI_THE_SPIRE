"""Match the actual cards, upgrades, wallet, health and inventory after every original click."""
from . import original,edition
from ... import campaign
from ..following_combat.capture import replay,step
from ...wall.verify import legal
from ...event_results.session import deck,relics
from ...shop_range.audit import REL
from ...late_shops.courier.training import campaign as checks
from ..discovery_mechanics.compare_bowl import norm
from ...shop_range.followup import effects
from ...deep_events.v70_encounters.verify import fork_each
import json

NATIVE_IDS={'NEOWS_LAMENT':'NeowsBlessing','NLOTHS_HUNGRY_FACE':'NlothsMask','TOXIC_EGG':'Toxic Egg 2','MOLTEN_EGG':'Molten Egg 2'}

def run(i):
    case=campaign.read(original.FAILURES/f'{i}.json');reference=campaign.read(original.HERE/f'RETAIL_{i}.json')
    e,s,f=replay(edition,case['job'],case['actions'])
    ids=e._source._backend.CARD_IDS;potion={x['wire']:x['id'] for x in effects.POOL}
    assert f.page=='COMBAT_REWARD'
    def button(frame,k,n=0):
        return [a for a in legal(frame) if 110<=a<170 and frame.state.vector[322+6*(a-110)]==k][n]
    def read(frame):
        v=frame.state.vector
        kinds=[int(v[322+6*(a-110)]) for a in legal(frame) if 110<=a<170]
        return dict(hp=list(v[:3]),deck=[[ids[c-1],u] for c,u in deck(v)],
                    belt=[potion[x] if x else 'Potion Slot' for x in v[17:17+int(v[16])]],
                    held=[norm(NATIVE_IDS.get(REL[k],REL[k])) for k,_ in relics(v)],kinds=kinds,
                    cards=[[ids[int(v[323+6*(a-110)])-1],int(v[324+6*(a-110)])] for a in legal(frame) if 110<=a<170 and v[322+6*(a-110)]==1])
    rows=[]
    for r in reference['rows']:
        model=read(f)
        assert f.policy_mask==f.supported_actions and not f.action_gaps,(i,f.page,f.action_gaps)
        assert model['hp']==[r['hp'],r['max_hp'],r['gold']] and model['deck']==r['deck'] and model['belt']==r['belt'] and model['held']==[norm(k) for k in r['relics']],(i,r['screen'],model,r)
        assert f.page==r['screen'] and r['cards']==model['cards'],(i,'cards',r['cards'],model['cards'])
        if f.page=='COMBAT_REWARD':
            assert r['options']==[{2:'relic',5:'emerald_key',3:'potion',4:'gold',15:'card'}[k] for k in model['kinds']],(i,'offered',r['options'],model)
        else:
            assert len(r['options'])==len(model['kinds']) and ('bowl' in r['options'])==(14 in model['kinds'])
        choice=r.get('selected');rows.append(dict(selected=choice,screen=f.page,physical=model))
        if choice is not None:
            a=button(f,2) if choice=='relic' else button(f,15) if choice=='card' else button(f,14) if choice=='bowl' else button(f,1,int(r['sent'].split()[1]))
            f=step(s,f,a)
    _,data=checks.worker(case['job'],edition.__name__,2000);result=json.loads(data)
    campaign.write(original.HERE/f'PAIRED_{i}.json',dict(seed=case['job']['seed'],trace=result['trace_sha256'],reason=result['reason'],actions=len(result['actions']),
        repeat=result['determinism']['matched'],fields=rows,floor=result['engine_floor'],cause=result['cause'],signature=edition.interface_signature().state_sha256))
    print(i,result['reason'],result['engine_floor'],len(result['actions']),flush=True)
if __name__=='__main__':
    import sys
    for value in sys.argv[1:]:run(int(value))
