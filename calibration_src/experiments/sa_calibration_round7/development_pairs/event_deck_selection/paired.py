"""Follow the original settled UUID-bearing input trace and compare the controller after each input."""
from .survey import HERE,CASES,IDS,campaign,replay,step
from . import edition,session
from ...wall.verify import legal
from silent_env.action193 import choice_action
from ...shop_range.followup.effects import POOL
from ..discovery_mechanics.survey import POT
from ..matching_inventory.retail import norm

def run(i):
    native=next(HERE.glob(f'RETAIL_{i}_*.json'));r=campaign.read(native)
    case=campaign.read(CASES/f'{i}.json')
    e,s,f=replay(edition,case['job'],case['actions'][:-1])
    before=session.current_deck(e);names=e._source._backend.CARD_IDS
    names_potion={x['wire']:x['id'] for x in POOL}
    chosen=None;details=[]
    for n,row in enumerate(r['rows']):
        target=row.get('target')
        v=f.state.vector;deck=session.current_deck(e);native_deck=row['deck']
        assert [[names[c-1],u] for c,u,m,b in deck]==[c[1:] for c in native_deck],(i,n,target,deck,native_deck)
        assert v[:3]==(row['hp'],row['max_hp'],row['gold'])
        belt=[names_potion.get(it,'Potion Slot') for it in v[17:17+int(v[16])]]
        assert list(map(norm,belt))==[norm(p[0]) for p in row['belt']],(i,n,belt,row['belt'])
        actual=set(legal(f));expects=set()
        for j,(_,use,discard) in enumerate(row['belt']):
            if 'potion' in row['commands']:
                if use:expects.add(70+j)
                if discard:expects.add(105+j)
        if row['screen']=='GRID':
            assert tuple(203+j for j in row['shown'])==v[2684:2684+len(row['shown'])]
            if row['confirm']:
                expects|={172,173}
                assert chosen is not None and v[325+6*chosen] and v[28]==1
            else:
                expects|={choice_action(j) for j in range(len(row['shown']))}
                assert v[28]==0
        else:
            expects|={choice_action(j) for j in range(len(row['options']))}
        assert actual==expects,(i,n,target,actual,expects)
        if n and any(name=='Lizard Tail' for name,val in row['relics']):
            assert int(v[2771])==int(['Lizard Tail',-2] in row['relics'])
        details.append(dict(step=n,phase=f.page,controls=sorted(actual),displayed_indexes=row['shown'],
                            selected_index=row.get('chosen_position'),stats=list(v[:3]),deck=len(deck),belt=belt))
        if target is None:break
        if target.startswith('option'):a=choice_action(int(target[6:]))
        elif target.startswith('slot'):
            chosen=int(target[4:])%len(row['shown']);a=choice_action(chosen)
        elif target=='undo':a=173;chosen=None
        elif target=='confirm':a=172
        else:
            _,cmd,slot=target.split();a=(70 if cmd=='use' else 105)+int(slot)
        f=step(s,f,a)
    end=step(s,f,110)
    assert end.state.vector[6]==5
    bind=next(rr for rr in r['rows'] if rr['shown'])
    ref=[dict(row=j,master_index=idx,native_uuid=bind['deck'][idx][0],face=bind['deck'][idx][1:]) for j,idx in enumerate(bind['shown'])]
    campaign.write(HERE/'paired'/f'{i}.json',dict(index=i,seed=case['job']['seed'],source=campaign.sha(native),
        signature=edition.interface_signature().state_sha256,controls=details,physical_bindings=ref,retail_selected=r['selected'],map_after=end.state.vector[:6]))
    print(i,len(ref),len(details),'matched',flush=True)
if __name__=='__main__':
    import sys
    (HERE/'paired').mkdir(exist_ok=True)
    for i in (map(int,sys.argv[1:]) if len(sys.argv)>1 else IDS):run(i)
