from functools import lru_cache
from tempfile import TemporaryDirectory
from ..discovery_boundaries import classify as source,edition as previous,smith
from ...shop_range.followup.effects import reader
from ...wall.verify import legal
from . import session,edition

def inputs():
    case=source.campaign.read(source.HERE/'case-1053.json')
    route=next(row for row in source.campaign.read(source.HERE/'ROUTES.json')['cases'] if row['index']==1053)
    return case['job'],route['inputs']

@lru_cache(maxsize=1)
def diagnostic():
    with TemporaryDirectory() as temp:
        return session.build(temp,session.HERE/'diagnostic.cpp','_r7_bottled_deletion_controls')

def physical(module):
    job,seq=inputs();e,s,f=source.replay(module,job,seq[:89]);native=session.observer()
    def observe(frame):
        v=frame.state.vector;names=e._source._backend.CARD_IDS
        return dict(page=frame.page,available=legal(frame),menu_gaps=frame.action_gaps,bottle_coordinates=v[3114:3118],
                    actual_indices=native.references(e._source._env),stage=v[:7],potion_relic_rng=reader().streams(e._source._env),
                    physical=[(names[c[0]-1],*c[1:]) for c in smith.old.current_deck(e)])
    frames=[observe(f)]
    for action in seq[89:]:
        f=source.step(s,f,action);frames.append(observe(f))
    return frames

def grids():
    j,seq=inputs();e,_,_=source.replay(previous,j,seq[:89]);origin=e._source._env;ext=diagnostic();n=session.observer();evidence=[]
    cases=[
        ('remove curse',4,[14],False,False),
        ('offer curse at Bonfire Spirits',8,[14],False,False),
        ('remove noncurse before bottle',4,[4],False,False),
        ('remove noncurse after bottle',4,[16],False,False),
        ('remove different identical copy before bottle',4,[1],True,False),
        ('remove curse and a second selected card',4,[14,4],False,False),
        ('all three bottled and removing a noncurse',4,[2],False,True)]
    for name,mode,selected,duplicate,three in cases:
        env=origin.clone();ext.open(env,mode,len(selected),duplicate,three)
        old=n.references(env);cards=ext.cards(env);ticket=n.prepare(env);assert ticket is not None
        if duplicate:assert cards[1]==cards[16] and old[1]==16
        assert not n.settle(env,ticket)
        for pos in selected:ext.choose(env,pos)
        raw=n.references(env);after=ext.cards(env)
        assert after==[c for i,c in enumerate(cards) if i not in selected]
        wanted=[pos-sum(i<pos for i in selected) if pos!=-1 else -1 for pos in old]
        delta=n.settle(env,ticket)
        assert n.references(env)==wanted and (raw!=wanted)==delta and not n.settle(env,ticket)
        assert all(after[w]==cards[old[k]] for k,w in enumerate(wanted) if w>=0)
        evidence.append(dict(case=name,physical_selection=selected,before=old,vanilla_after=raw,corrected=wanted,changed=delta,selected_cards=[cards[x] for x in selected],surviving_bottled=[after[x] for x in wanted if x>=0]))
    env=origin.clone();ext.open(env,3,1,False,False);assert n.prepare(env) is None
    return evidence

def run():
    historical=physical(previous);now=physical(edition);job,seq=inputs()
    assert historical[0]==now[0] and all(row['actual_indices']==[-1,14,-1] for row in now[1:])
    assert historical[1]['physical'][15][0]=='Dagger Throw' and now[1]['physical'][14][0]=='Blade Dance'
    assert historical[-1]['available']==[] and now[-1]['available']==list(range(110,124))+[173]
    assert all(a['stage']==b['stage'] and a['potion_relic_rng']==b['potion_relic_rng'] for a,b in zip(historical,now))
    for i in range(14):
        e,s,f=source.replay(edition,job,seq)
        deck=smith.old.current_deck(e);f=source.step(s,f,110+i);f=source.step(s,f,172)
        assert (deck[14][0],deck[14][3])==(smith.old.current_deck(e)[14][0],True)
        assert session.observer().references(e._source._env)==[-1,14,-1]
    result=dict(seed=job['seed'],job=job,original_inputs=seq,old=historical,new=now,all_14_upgrades_confirmed=True,controlled_grids=grids())
    source.campaign.write(session.HERE/'VERIFIED.json',result)
    print([(r['case'],r['changed']) for r in result['controlled_grids']],flush=True)
if __name__=='__main__':run()
