from hashlib import sha256
from . import capture,edition,session
from ... import episode,process_event_and_retain as baseline
from ...death_family import session as battle
from ...double_split import coordinates
from ...wall.verify import legal

def details(e,f):
    v=f.state.vector
    rows=session.boss.ROWS(v)
    kernel=battle.r3.ordinary.observer().inspect(e._source._env) if v[7] else None
    return dict(page=f.page,hp=v[0],gold=v[2],energy=v[901],belt=v[17:22],complete=f.policy_mask==f.supported_actions,
                public_monsters=[r[:10] for r in rows if r[0]],positions=kernel['physical_order'] if kernel else [],
                kernel_monsters=kernel['rows'] if kernel else [],next_actions=legal(f),gaps=f.action_gaps)

def physical_bindings(e,f):
    w=battle.r3.ordinary.observer().inspect(e._source._env)
    result={}
    for a in legal(f):
        if 10<=a<60:
            target,hand=divmod(a-10,10);storage=10+10*w['physical_order'][target]+hand
        elif 75<=a<100:
            target,belt=divmod(a-75,5);storage=75+5*w['physical_order'][target]+belt
        elif (addr:=coordinates.decode(a)):
            target=addr.target;slot=w['physical_order'][target]
            storage=(10+slot*10 if addr.kind=='play' else 75+slot*5)+addr.item
        else:storage=a
        bindings={b.policy_id:b.simulator_id for b in e._raw.bindings}
        if storage not in bindings:raise ValueError(f'Missing physical input {a}, expected {storage}')
        result[a]=bindings[storage]
    assert set(result.values())=={i for i,b in enumerate(e._raw.backend_mask) if b}
    return result

def choices(job,actions):
    e,s,f=capture.replay(edition,job,actions)
    assert legal(f) and not f.action_gaps and f.policy_mask==f.supported_actions
    mapping=physical_bindings(e,f);start=details(e,f)
    paths=[]
    for aid,raw in mapping.items():
        e,s,f=capture.replay(edition,job,actions)
        clone=e._source._env.clone()
        assert clone.is_valid(raw) and clone.step(raw)
        g=capture.step(s,f,aid)
        assert tuple(clone.observe())==e._raw.raw_base
        paths.append(dict(public=aid,raw=raw,after=details(e,g),full_physical_sha256=sha256(episode.state_bytes(tuple(clone.observe()))).hexdigest()))
    return dict(prefix=len(actions),start=start,choices=paths)

def weapons(job,prefix):
    engine,_,f=capture.replay(edition,job,prefix)
    menu=engine._r7_skill_grid
    results=[]
    for j,slot in enumerate(menu[2]):
        e,s,f=capture.replay(edition,job,prefix);old=session.horn.cards(e);a=session.attack.choice_action(j)
        clone=e._source._env.clone()
        assert clone.step(81+j)
        new=capture.step(s,f,a);actual=session.horn.cards(e)
        assert actual[0]==old[0]+(old[2][slot],) and actual[2]==old[2][:slot]+old[2][slot+1:]
        assert actual[1:2]+actual[3:]==old[1:2]+old[3:] and tuple(clone.observe())==e._raw.raw_base
        assert legal(new) and not new.action_gaps
        results.append(dict(action=a,draw_slot=slot,identity=list(old[2][slot]),post=details(e,new)))
    return results

def run():
    total=[]
    for path in sorted(capture.HERE.glob('[0-9]*.json')):
        row=capture.campaign.read(path);job=row['job'];seed=row['seed'];actions=row['actions']
        _,_,old=capture.replay(baseline,job,actions)
        assert not legal(old)
        initial=choices(job,actions)
        r=dict(seed=seed,original_edition=row['source'],baseline_status=old.action_gaps,initial=initial)
        if seed==4963285894029671703:
            r['original_grid_branches']=weapons(job,actions[:-1])
        else:
            length={983492775465905875:190,3954898568915420294:280}[seed]
            next_run=capture.campaign.read(capture.HERE/f'NEXT-{seed}.json')
            r['first_large_split']=choices(job,next_run['actions'][:length])
            if seed==3954898568915420294:
                r['horn_after_predator']=choices(job,next_run['actions'][:290])
        total.append(r);print(seed,len(initial['choices']),flush=True)
    capture.campaign.write(capture.HERE/'RESULT.json',dict(edition=edition.__name__,signature=edition.interface_signature().state_sha256,rows=total))
if __name__=='__main__':run()
