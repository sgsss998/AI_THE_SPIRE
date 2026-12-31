"""Run static search and the production VecEnv loop against original-backed public battle decisions."""
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
import gzip,json
import numpy as np
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import paired,profile,retail_profile
from ...three_key_endgame import dream_edition
from . import build

HERE=Path(__file__).resolve().parent
NAMES=('shield-left','shield-right','shield-right-pass','shield-pass','heart-35-fixes','heart-1014-fixes','heart-fragile','victory-35')

def baseline(name):
    cfg=paired.campaign.read(paired.HERE/'HEART_VICTORY.json') if name=='victory-35' else None
    with gzip.open(paired.HERE/(name+'-retail.json.gz'),'rt') as fd:r=json.load(fd)
    cfg=r['conditions'];runtime=SimpleNamespace(make_engine=lambda:retail_profile.make_engine(original_sources=[]),make_session=retail_profile.make_session)
    e,s,f=paired.prepared(runtime,cfg['seed'],lambda core:paired.setup().prepare(core,cfg['heart'],cfg['hp'],cfg.get('pyramid',False)))
    return e,s,paired.sim.step(s,f,110),r

def difference(a,b):
    return np.flatnonzero(np.asarray(a)!=np.asarray(b)).tolist()
def make_batch(mod,copies,seed):
    box=mod.Batch(len(copies));box.reset([seed]*len(copies))
    for j,copy in enumerate(copies):box._fixture(j,copy)
    return box
def physical(before,f):
    offered={i for i,x in enumerate(f.supported_actions) if x}
    bindings={b.policy_id:(b.simulator_id,) for b in before._raw.bindings}
    hand=before._raw.hand_order
    if hand.active and len(hand.selected)==1 and before._raw.choice_metadata['selection']['pick_count']==1:
        for j,slot in enumerate(hand.remaining):
            if 110+j in offered and 110+j not in bindings:
                bindings[110+j]=(81+hand.selected[0],81+slot)
    if offered!=set(bindings):raise ValueError((offered,set(bindings),f.page))
    return bindings
def terminal_obs(box,j,ended):
    return np.array(box.final_obs[j] if ended else box.obs[j],copy=True)
def named_diffs(left,right):
    return {k:[left.get(k),right.get(k)] for k in set(left)|set(right) if left.get(k)!=right.get(k)}
def root_truth(public_engine,after):
    core=public_engine._source._env
    v=np.array(core.observe(),copy=True)
    if after.done and after.state.vector[4]==4 and after.state.vector[3]==55:
        for k in (993,1045):
            if after.state.vector[k+1]>0:v[k+7:k+10]=after.state.vector[k+7:k+10]
    return v

def run_game(name,native,old):
    e,s,f,r=baseline(name);seed=r['conditions']['seed'];env=e._source._env
    vec=make_batch(native,[env],seed);historic=make_batch(old,[env],seed)
    rows=[];histories=[];expanded=0;offered=0;atomic=0;collapsed=0;pruned=[];failures=[];legacy_differences=[]
    for ri,row in enumerate(r['rows']):
        if row['command'] is None:break
        a=paired.action(row['command']);bindings=physical(e,f);main_seq=bindings[a];k=e._source._env
        assert len(main_seq)==1,(a,main_seq)
        main=main_seq[0];fixed_before=vec._state(0,False);assert fixed_before.steps==k.steps
        offered+=len(bindings)
        for width in sorted({len(v) for v in bindings.values()}):
            items=[(aid,seq) for aid,seq in bindings.items() if len(seq)==width]
            box=make_batch(native,[fixed_before]*len(items),seed)
            copies=[fixed_before.clone() for _ in items]
            for ri2 in range(width):
                inputs=[seq[ri2] for aid,seq in items]
                if box.step(np.array(inputs,dtype=np.int32)):raise AssertionError(('Native batch rejected valid action',items))
                for j,raw in enumerate(inputs):
                    scalar=copies[j];before_scalar=scalar.clone()
                    if not native.step(scalar,raw):raise AssertionError(raw)
                    expected=np.array(scalar.observe());actual=terminal_obs(box,j,scalar.done)
                    if dif:=difference(expected,actual):failures.append(dict(at=ri,raw=raw,cross='vector-vs-native-scalar',indices=dif))
                    if bool(box.terminated[j])!=scalar.done or bool(box.truncated[j]) or bool(box.won[j])!=scalar.won:failures.append(dict(at=ri,raw=raw,cross='vector-terminal-flags'))
                    retained=box._state(j,bool(scalar.done))
                    if native.battle(retained)!=native.battle(scalar):failures.append(dict(at=ri,raw=raw,cross='vector-vs-scalar-hidden'))
                    if not scalar.done and difference(box.mask[j],scalar.mask()):failures.append(dict(at=ri,raw=raw,cross='vector-mask'))
                    if scalar.done and int(box.seed[j])!=seed+len(items):failures.append(dict(at=ri,raw=raw,cross='automatic-next-seed'))
                    if 81<=raw<145 and e._raw.hand_order.active and e._raw.choice_metadata['selection']['multi_task']:
                        collapsed+=1;continue
                    branch=native.branch(before_scalar,raw);listed=branch.pop('enumerated')
                    if not listed:pruned.append(dict(at=ri,raw=raw))
                    correct=native.battle(scalar)
                    if diff:=named_diffs(correct,branch):failures.append(dict(at=ri,raw=raw,cross='static-search-vs-scalar',fields=diff))
                    expanded+=1
        before_clone=k.clone();assert before_clone.step(main)
        prev=f;f=paired.sim.step(s,f,a)
        for batch in (vec,historic):assert batch.step(np.array([main],dtype=np.int32))==0
        final=bool(vec.terminated[0]);actual=terminal_obs(vec,0,final);truth=root_truth(e,f)
        canon=difference(actual,truth)
        if canon:failures.append(dict(at=ri,raw=main,cross='retail-public-physical',indices=canon,values=[[float(actual[z]),float(truth[z])] for z in canon]))
        legacy_indices=difference(before_clone.observe(),truth)
        if legacy_indices:legacy_differences.append(dict(at=ri,raw=main,indices=legacy_indices))
        old_obs=terminal_obs(historic,0,bool(historic.terminated[0]));wrong=difference(old_obs,truth)
        if wrong:histories.append(dict(at=ri,raw=main,indices=wrong))
        if final:
            assert int(vec.seed[0])==seed+1 and f.done;finished=vec.pop_episodes()
            assert len(finished)==1 and finished[0]['slot']==0 and not vec.pop_episodes()
        rows.append(dict(at=ri,public_action=a,native_action=main,whole_raw_equal=not canon,terminal=final,won=bool(vec.won[0]),legal_count=len(bindings)))
    return dict(case=name,original_sha=paired.campaign.sha(paired.HERE/(name+'-retail.json.gz')),mainline=rows,counterfactual_vec_actions=offered,
        static_edges=expanded,physical_picker_operations_covered_by_vector=collapsed,pruned_static_actions=pruned,old_static_mainline_differences=histories,
        earlier_python_bare_clone_differences=legacy_differences,unresolved=failures)

def run(native,old):
    data=dict(signature=build.signature(True),historical=build.signature(False),openmp_enabled=native.openmp,public=retail_profile.interface_signature().state_sha256,cases=[])
    for name in NAMES:
        case=run_game(name,native,old);data['cases'].append(case)
        paired.campaign.write(HERE/'RESULTS.json',data)
        print(name,len(case['mainline']),case['counterfactual_vec_actions'],len(case['unresolved']),case['unresolved'][:1],flush=True)
if __name__=='__main__':
    import sys
    mods=[build.open_build(p) for p in sys.argv[1:]] if len(sys.argv)>1 else [build.load(True),build.load(False)]
    run(*mods)
