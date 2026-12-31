import json
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from . import candidate,session,retail
from .. import verify_belt as old
from ...campaign import write
from ...triage import rows
from ...wall.verify import legal,step
from ...shop_range.audit import REL
from ...event_results.session import TYPES
HERE=session.HERE


def at(row,index):
    e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(row['seed'])
    for a in row['actions'][:index]:f=step(s,f,a)
    return e,s,f


def consume(row,index,slot,drink):
    e,s,f=at(row,index);wire=int(f.state.vector[17+slot]);before=f
    k=session.extension();prior=k.cards(e._source._env);rng=tuple(k.rng(e._source._env))
    aid=(70 if drink else 105)+slot;assert aid in legal(f),(row['seed'],index,aid,legal(f))
    f=step(s,f,aid);assert f.state.vector[17+slot]==0 and k.cards(e._source._env)==prior and tuple(k.rng(e._source._env))==rng
    assert [v for v in f.state.vector[-150:-100] if v]==([6*wire] if drink else [])
    picks=[]
    while 172 not in legal(f):
        assert 110 in legal(f) and len(picks)<10;f=step(s,f,110);picks.append(110)
    f=step(s,f,172);picks.append(172)
    return e,s,f,rng,picks

def sample(job):
    row,name,index,slot=job
    e,s,f,rng,choices=consume(row,index,slot,True);env=e._source._env;k=session.extension()
    result=dict(seed=row['seed'],index=index,slot=slot,potion=name,inputs=choices)
    if name=='BLESSING_OF_THE_FORGE':
        b,_,g,_,_=consume(row,index,slot,False);unmodified=k.cards(b._source._env);upgraded=k.cards(env)
        assert unmodified[1:]==upgraded[1:];pairs=[]
        for c,d in zip(unmodified[0],upgraded[0],strict=True):
            identity,ref,level,*_=c;eligible=TYPES[str(identity-1)] in ('ATTACK','SKILL','POWER') and not level
            assert d[:2]==c[:2] and d[2]==level+int(eligible),(row['seed'],c,d)
            pairs.append(dict(card_id=identity,physical_ref=ref,upgrade_before=level,after=d[2],eligible=eligible))
        assert not any(f.state.vector[-150:-100]);return dict(result,physical_hand=pairs,unchanged_discard_and_draw=True)
    allowed=[110,111,112]+([] if name=='COLORLESS_POTION' else [177])
    raw=e._raw;assert raw.choice_metadata['selection']['task_name']=='DISCOVERY' and legal(f)==allowed,(row['seed'],index,legal(f),f.action_gaps)
    offer=[r['card_identity']['native_id'] for r in raw.choice_metadata['choices'][:3]];assert len(set(offer))==3
    wire=[r['card_identity']['observation_id'] for r in raw.choice_metadata['choices'][:3]];post_rng=list(k.rng(env))
    before=k.cards(env);branches=[]
    bark=any(REL.get(int(x))=='SACRED_BARK' for x in f.state.vector[32:112:2] if x)
    for aid in allowed:
        if aid!=110:e,s,f,_,_=consume(row,index,slot,True)
        env=e._source._env
        assert k.cards(env)==before
        f=step(s,f,aid);after=k.cards(env)
        pre={c[1] for g in before for c in g};requested=wire[aid-110] if aid!=177 else None
        added=[c for g in after for c in g if c[1] not in pre]
        assert len(added)==(0 if requested is None else 1+int(bark)),(aid,requested,added)
        if added:assert all(c[0]==requested and c[4]==min(0,c[3]) for c in added),(row['seed'],name,aid,requested,added)
        assert not any(f.state.vector[-150:-100])
        branches.append(dict(action=aid,added_physical_cards=added,simulator_rng_after_pick=k.rng(env)))
    return dict(result,kind=session.DISCOVERY[name],rng_before=rng,simulator_rng_at_offer=post_rng,faces=offer,branches=branches)


def main():
    known=json.loads((HERE.parent/'BELT.json').read_text());raw=json.loads((HERE.parent/'ALL_HANDS.json').read_text())
    selected={(r['seed'],v['index']):v['selected'] for r in raw['with_hand'] for v in r['observations']}
    records={r['seed']:r for _,r in rows(old.survey.RUNS/'discovery-300-v34')};groups={}
    for r in known['rows']:
        for c in r['cases']:
            for j,n in enumerate(c['belt']):
                if n not in session.POTIONS:continue
                key=(n,bool(selected[r['seed'],c['index']]),sum(bool(k) for k in c['belt']))
                pick=groups.setdefault(key,[])
                if len(pick)<1:pick.append((r['seed'],c['index'],j))
    jobs=[(records[seed],k[0],i,j) for k,rows_ in groups.items() for seed,i,j in rows_]
    with ProcessPoolExecutor(3) as pool:cases=list(pool.map(sample,jobs))
    write(HERE/'BRANCHES.json',cases);offers=[a for a in cases if 'faces' in a]
    native=retail.generate(offers)
    for a,(faces,rng,end) in zip(offers,native,strict=True):
        assert (faces,rng)==(a['faces'],a['simulator_rng_at_offer']),(a['seed'],a['potion'],a['faces'],faces,a['simulator_rng_at_offer'],rng)
        a['vanilla_original_java_faces']=faces;a['vanilla_original_java_rng']=rng;a['end_original_timing']=end
        assert all(list(b['simulator_rng_after_pick'])==end['sixty'][1] for b in a['branches'])
        assert end['thirty'][1]!=end['sixty'][1]
    write(HERE/'RESULT.json',dict(source='Vanilla DiscoveryAction generation with original card pools and exact RNG state at capture',cases=cases,historical_original_power_offer='../../power_potion/RESULT.json',
       post_pick_rng_scope='Compared RNG after each actual simulator pick with original 60 Hz action clock until completion. Original 30 Hz measured separately. For colorless the no-input original diagnostic measures updates only and is not a legal menu skip.',distinct_cases=len(cases)))
    print(len(cases),len(offers),sum(len(a['branches']) for a in offers))
if __name__=='__main__':main()
