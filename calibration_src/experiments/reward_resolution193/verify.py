import json
from collections import Counter
from pathlib import Path
from dataclasses import replace
from hashlib import sha256
from .session import PaidCardsEngine,make_session,HERE,checked_rows
from .classify import data,inspect,step
from silent_env.native_compare import load_native_capture
from .classify import GoldEngine,baseline
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch

def read(p):return json.loads(p.read_bytes())
def ids(f):return [i for i,b in enumerate(f.supported_actions) if b]
def engine_deck(f,b):
    v=f.state.vector
    return [(b.CARD_IDS[int(v[o])-1],v[o+1]) for o in range(706,898,2) if v[o]]
def paired(seed):
    d=HERE.parents[1]/'native_runtime'/f'compact_fixture_paid_card_seed{seed}';objects=d/'fixture_control/observations'
    br,=(d/'bridge/sessions').iterdir();oracle,=d.glob('native_oracle/*/native_oracle.jsonl')
    actions=[110,112,110 if seed==55 else 177,110];e=PaidCardsEngine();s=make_session(e);f=s.reset(seed)
    deck=None;offer=None;result=[];version=None
    for i in range(5):
        sample=objects/f'{i:04d}';b=read(sample/'bridge_snapshot.json');g=b['raw']['game_state'];c=b['raw']['capture_alignment']
        evidence=load_native_capture(oracle,c['capture_id'],bridge_log=br/'raw.jsonl',scope=dict(native_session=c['native_session'],bridge_session=b['session'],bridge_sequence=b['sequence'],native_after_sequence=0,native_through_sequence=c['native_record_sequence']))
        n=evidence.payload;assert n==read(sample/'native_payload.json') and evidence.evidence['bracket_verified'] and evidence.evidence['exact_capture_binding'] and evidence.evidence['bridge_raw_sha256']==b['raw_hash']
        assert n['public_ui']['kind']==g['screen_type']==['EVENT','EVENT','CARD_REWARD','EVENT','MAP'][i]
        assert f.state.vector[6]==[1,1,10,1,5][i] and f.state.vector[:6]==(n['player']['hp'],n['player']['max_hp'],n['gold'],n['floor'],n['act'],20)==(g['current_hp'],g['max_hp'],g['gold'],g['floor'],g['act'],20)
        real=[(r['id'],r['times_upgraded'],r['uuid']) for r in n['master_deck']]
        assert real==[(r['id'],r['upgrades'],r['uuid']) for r in g['deck']]
        assert [(k,u) for k,u,_ in real]==engine_deck(f,e._source._backend)
        if i==0:deck=real
        if i<3 or seed==57:assert real==deck
        elif i>=3:assert real[:13]==deck and real[13][:2]==offer[0] and len(real)==14 and real[13][2] not in {uuid for _,_,uuid in deck}
        if i==2:
            opts=n['public_ui']['fields'];native=[(r['id'],r['times_upgraded'],r['uuid']) for r in opts['offered_cards']]
            assert native==[(r['id'],r['upgrades'],r['uuid']) for r in g['screen_state']['cards']]
            offer=[(k,u) for k,u,_ in native];v=f.state.vector
            assert offer==[(e._source._backend.CARD_IDS[int(v[j+1])-1],v[j+2]) for j in (322,328,334)] and opts['skip_available']
            assert len(native)==len({r[2] for r in native})==3 and ids(f)==[110,111,112,177]
        if i==3:assert ids(f)==[110] and g['choice_list']==['leave']
        if i==4:
            assert s.route_columns(frame_id=f.frame_id)==tuple(r['x'] for r in g['screen_state']['next_nodes'])
        result.append(dict(page=f.page,raw_sequence=b['sequence'],capture=c['capture_id'],hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],deck=len(real)))
        if i<4:
            r=read(d/f'fixture_control/attempt_{i+1:04d}.json')
            assert r['before']==b and r['action_id']==actions[i] and r['status']=='observed_transition'
            f=step(s,f,actions[i])
    assert read(d/'fixture_receipt.json')['initializations']==1 and read(d/'process.json')['pid']==read(d/'process_exit.json')['pid'] and read(d/'process_exit.json')['returncode']==143
    return dict(seed=seed,actions=actions,offer=offer,frames=result)

def behavior():
    archive=read(HERE/'STOPS.json')
    targets=[r for r in archive if r['prior']=='NEOW_OFFERS' and r['rows'][0][0]=='CARD']
    out=[]
    for r in targets:
        seed=r['seed']
        old=baseline(GoldEngine());blocked=step(old,step(old,old.reset(seed),110),112)
        assert blocked.page=='REWARD_UNVERIFIED' and not ids(blocked)
        for aid in (110,111,112,177):
            e=PaidCardsEngine();s=make_session(e);f=step(s,s.reset(seed),110);cost=int(f.state.vector[336]);bonus=int(f.state.vector[335])
            pre=engine_deck(f,e._source._backend);f=step(s,f,112)
            if cost==5:assert f.page=='REWARD_UNVERIFIED' and not ids(f);break
            assert f.page=='NEOW_CARD_OFFER' and ids(f)==[110,111,112,177] and f.policy_mask is None
            stale=f;deck=engine_deck(f,e._source._backend);assert deck==pre
            v=f.state.vector
            assert v[:3]=={3:(59,60,99),4:(59,66,0),6:(44,66,99)}[cost] and not any(v[340:706])
            if aid!=177:
                j=322+6*(aid-110);expected=deck+[(e._source._backend.CARD_IDS[int(v[j+1])-1],v[j+2])]
            else:expected=deck
            f=step(s,f,aid);assert f.page=='NEOW_CARD_LEAVE' and engine_deck(f,e._source._backend)==expected and ids(f)==[110]
            try:step(s,stale,aid)
            except StaleFrameError:pass
            else:raise AssertionError('Replayed paid item on old frame')
            f=step(s,f,110);assert f.state.vector[6]==5 and f.state.vector[:3]==v[:3] and engine_deck(f,e._source._backend)==expected
        out.append(dict(seed=seed,bonus=bonus,cost=cost,branches=0 if cost==5 else 4))
    assert len(out)==23 and sum(r['branches'] for r in out)==80
    return out

def verify():
    pts=[paired(seed) for seed in (55,57)]
    return dict(classified_stops=63,paid_offers=23,costs_reviewed=behavior(),native=pts,
                direct_native_pick=55,direct_native_skip=57,capability='chosen color + rarity bound before receiving exact row',
                native_fixture_initializations=2,natural_runs=0,training_eligible=False)
if __name__=='__main__':(HERE/'RESULT.json').write_text(json.dumps(verify(),indent=2)+'\n')
