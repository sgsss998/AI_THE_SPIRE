"""Same-seed intervention in two genuine policy sessions before the first Talk observation."""
import json
import struct
from dataclasses import fields
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from experiments.compact_transitions193 import make_session,DecisionEngine
from experiments.common_relic193.rules import relic_id,OFFER
from experiments.policy_event_integration.session import load_extension
from silent_env.action193 import POLICY_VERSION,ACTION_COUNT

HERE=Path(__file__).resolve().parent
BUILD=HERE/'build/88598af4-b025-440b-84df-ed0eaba1082c/BUILD.json'
PIN='a45f86bb5376860457c8a61512af5f343d37c27f77c09c8ba990e6adbd76538d'
# Independent expected coordinates fixed before calling reset or selecting the award.
CASES=((12,'SNECKO_SKULL','LANTERN',(0,0),()),
       (36,'NUNCHAKU','LANTERN',(1,0),()),
       (35,'WHETSTONE','OMAMORI',(0,3),(2,5)))

def digest(value):
    return sha256(json.dumps(value,separators=(',',':')).encode()).hexdigest()

def checked_vector(v):
    assert len(v)==3118
    return sha256(struct.pack('<3118d',*v)).hexdigest()

def mask_bits(mask):
    return None if mask is None else [i for i,b in enumerate(mask) if b]

def valid_mask(mask):
    assert type(mask) is tuple and len(mask)==ACTION_COUNT and all(type(x) is bool for x in mask)

def step(session,f,a):
    assert f.supported_actions[a] and f.action_version==POLICY_VERSION
    g=session.step(a,action_version=f.action_version,frame_id=f.frame_id)
    assert g.frame_id!=f.frame_id
    return g

def arm(probe,seed,known,replacement=None):
    b=DecisionEngine();s=make_session(b)
    source=b._source
    original=source._capture
    shots=[]
    def before_capture():
        assert source._current is None and len(shots)==0
        env=source._env;before=probe.audit(env)
        assert before['seed']==seed and before['steps']==before['floor']==0 and before['common'][0]==known
        changed_at=probe.swap_head(env,known,replacement) if replacement is not None else None
        after=probe.audit(env);expected=before['common'][:]
        if replacement is not None:
            assert changed_at>0 and expected[changed_at]==replacement
            expected[0],expected[changed_at]=expected[changed_at],expected[0]
        assert after==before|{'common':expected}
        shots.append((before,after,changed_at))
        return original()
    # reset() creates the kernel internally. Intervene before its first capture, then immediately remove the hook.
    with patch.object(source,'_capture',before_capture):
        talk=s.reset(seed,ascension=20,final_act=True)
    assert len(shots)==1 and talk.page=='NEOW_TALK'
    return b,s,talk,shots[0]

def run_case(probe,seed,left_name,right_name,counters,upgrades):
    left_id,right_id=map(relic_id,(left_name,right_name))
    left,s,a,x=arm(probe,seed,left_id)
    right,t,b,y=arm(probe,seed,left_id,right_id)
    el,er=left._source._env,right._source._env
    assert el is not er and x[0]==y[0] and x[0]==x[1]
    # Record expected hidden first IDs before either branch submits the Talk/Claim actions.
    branches=[(s,el,x[1]),(t,er,y[1])]
    heads=[row['common'][0] for _,_,row in branches];assert heads==[left_id,right_id]
    stages=[]
    for page,action,bits in [('NEOW_TALK',110,[110]),('NEOW_OFFERS',111,[110,111,112,113])]:
        assert a.page==b.page==page and a.frame_id!=b.frame_id and a.engine_steps==b.engine_steps==0
        assert all(getattr(a,f.name)==getattr(b,f.name) for f in fields(a) if f.name!='frame_id')
        assert a.state.vector[32:36]==(relic_id('RING_OF_THE_SNAKE'),0,0,0)
        if page=='NEOW_OFFERS':assert a.state.vector[328:334]==OFFER
        for frame in (a,b):
            valid_mask(frame.policy_mask);valid_mask(frame.supported_actions)
            assert mask_bits(frame.policy_mask)==bits==mask_bits(frame.supported_actions)
        for _,env,expected in branches:
            assert probe.audit(env)==expected
        stages.append(dict(page=page,vector_sha256=[checked_vector(f.state.vector) for f in (a,b)],
                           total_state_cells=3118,legal_mask_bits=bits,supported_bits=bits,total_actions=193))
        a,b=step(s,a,action),step(t,b,action)
    assert left._source._env is el and right._source._env is er
    assert a.page==b.page=='NEOW_RESULT' and a.engine_steps==b.engine_steps==1
    for f,observed_id,expected_counter,(_,env,old) in zip((a,b),heads,counters,branches,strict=True):
        assert f.state.vector[34:36]==(observed_id,expected_counter) and f.state.vector[1762]==2
        assert f.policy_mask is None and mask_bits(f.supported_actions)==[110]
        assert probe.audit(env)['common']==old['common'][1:]
    # Only the ID, counter (when distinct), and Whetstone's two exact upgrade flags may differ.
    expected={34}|({35} if counters[0]!=counters[1] else set())|{707+2*j for j in upgrades}
    def diff(a,b):return [i for i,(x,y) in enumerate(zip(a,b,strict=True)) if x!=y]
    actual=diff(a.state.vector,b.state.vector)
    assert set(actual)==expected
    assert [j for j,v in enumerate(a.state.vector[707:732:2]) if v]==list(upgrades) and not any(b.state.vector[707:732:2])
    stages.append(dict(page=a.page,known_acquisitions=[[a.state.vector[34],a.state.vector[35]],[b.state.vector[34],b.state.vector[35]]],
                       legal_mask_known=False,supported_bits=[110],exact_different_cells=actual,
                       vector_sha256=[checked_vector(f.state.vector) for f in (a,b)]))
    a,b=step(s,a,110),step(t,b,110)
    assert a.page==b.page=='DELEGATED' and a.engine_steps==b.engine_steps==1 and a.state.vector[6]==b.state.vector[6]==5
    assert a.policy_mask==b.policy_mask and a.supported_actions==b.supported_actions
    assert set(diff(a.state.vector,b.state.vector))==expected and [f.state.vector[34] for f in (a,b)]==heads
    return dict(seed=seed,normal_head=left_name,swapped_head=right_name,hidden_indices_swapped=[0,y[2]],
        rng_streams_unchanged_by_swap=len(x[1]['all_rng']),other_pool_counts=[len(x[1][k]) for k in ('uncommon','rare','shop','boss')],
        hidden_heads_before_first_frame=heads,common_pool_fingerprints=[digest(row['common']) for _,_,row in branches],
        observations=stages,following_map=dict(unchanged_legal_mask=True,persisting_differences=sorted(expected)))

def verify():
    probe=load_extension(BUILD,PIN)
    return dict(cases=[run_case(probe,*case) for case in CASES],simulator_only=True,targeted_native_starts=0,
                natural_starts=0,training_eligible=False,test_probe_receipt=PIN,entrypoint='experiments.compact_transitions193.make_session(DecisionEngine())')
if __name__=='__main__':
    result=verify();(HERE/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
    print([(r['seed'],r['observations'][-1]['exact_different_cells']) for r in result['cases']])
