from itertools import permutations
from concurrent.futures import ProcessPoolExecutor
import gzip,json
from silent_env.native_compare import json_hash,load_native_capture
from experiments.sa_calibration_round6.reference import read,sha,write,ROOT
from .. import books_and_gifts as base
from ..death_family.verify import step
from ..wall.verify import legal
from ..event_results.session import deck
from . import neow,survey

def evidence():
    cases=[('compact_fixture_neow_transform_seed16','0002','0006'),('compact_fixture_neow_transform_seed46','0002','0005'),('compact_native_r4_neow48_001','settled_grid','after_3')]
    out=[]
    for folder,grid,leave in cases:
        phases=[]
        for name in (grid,leave):
            p=ROOT/'native_runtime'/folder/'fixture_control/observations'/name
            b=read(p/'bridge_snapshot.json');g=b['raw']['game_state'];w=read(p/'evidence.json')['native']
            native=load_native_capture(p/'native_prefix.jsonl',w['capture_id'],bridge_log=p/'bridge_prefix.jsonl',scope=w['source_scope'])
            assert native.evidence['bracket_verified'] and native.evidence['exact_capture_binding'] and native.evidence['bridge_raw_sha256']==b['raw_hash']==json_hash(b['raw'])
            assert not any(q['can_discard'] or q['can_use'] for q in g['potions'])
            if name==leave:
                dialogs,=native.payload['public_ui']['fields']['dialogs']
                assert g['choice_list']==['leave'] and len(dialogs['options'])==1 and not dialogs['options'][0]['is_disabled']
                assert 'choose' in b['raw']['available_commands'] and not set(b['raw']['available_commands'])&{'potion','confirm','cancel','proceed'}
                phases.append(dict(kind='leave',seed=g['seed'],frame=b['raw_hash'],legal=[110]))
            else:
                aa=native.payload['independent_legal_actions'];cards=g['screen_state']['cards'];master=[c['uuid'] for c in g['deck']]
                assert aa['status']=='complete' and [(c['choice_index'],c['object_uuid']) for c in aa['semantic_actions']]==list(enumerate(c['uuid'] for c in cards))
                positions=[master.index(c['uuid']) for c in cards]
                assert positions==list(range(1,13))
                phases.append(dict(kind='grid',seed=g['seed'],frame=b['raw_hash'],instances=[c['uuid'] for c in cards],deck_positions=positions))
        out.append(phases)
    return out

def records():
    d=survey.HERE.parent/'runs/discovery-300-v32';g='neow_transform_optional_inputs_unverified'
    return [r for p in sorted(d.glob('shard-*.gz')) for r in map(json.loads,gzip.open(p,'rt')) if r['action_gap_counts'].get(g)]
def job(r):
    e=base.make_engine();s=base.make_session(e)
    start=s.reset(r['seed']);prefix=[]
    for a in r['actions']:
        if start.page=='NEOW_TRANSFORM_GRID':break
        prefix.append(a);start=step(s,start,a)
    assert start.page=='NEOW_TRANSFORM_GRID' and len(prefix)==2
    base_deck=deck(start.state.vector);cost=int(e._transform['cost']);out=[]
    for i,j in permutations(range(12),2):
        f=s.reset(r['seed'])
        for a in prefix:f=step(s,f,a)
        assert legal(f)==list(range(110,122)) and [int(f.state.vector[2684+k])-203 for k in range(12)]==list(range(1,13))
        ai,aj=110+i,110+j;f=step(s,f,ai)
        assert f.state.vector[28]==1 and f.state.vector[325+6*i]==1
        if j==(i+1)%12:
            f=step(s,f,ai);assert f.state.vector[28]==0
            f=step(s,f,ai)
        f=step(s,f,aj);f=neow.project(f,e)
        assert f.page=='NEOW_TRANSFORM_LEAVE' and f.policy_mask==f.supported_actions and not f.action_gaps and legal(f)==[110]
        u=f.state.vector;end=step(s,f,110);assert end.engine_steps==f.engine_steps and end.state.vector[6]==5 and deck(end.state.vector)==deck(u)
        # Curse draw timing may add a card after the original starter set.
        kept=[face for k,face in enumerate(base_deck[:13]) if k not in (1+i,1+j)]
        assert list(deck(u)[:11])==kept
        out.append(dict(first=i+1,second=j+1,received=deck(u)[11:]))
    return dict(seed=r['seed'],n=len(out),opening_cost=cost,hp_and_gold=u[:3],pairs=out)
def main():
    native=evidence()
    with ProcessPoolExecutor(3) as pool:rows=list(pool.map(job,records()))
    write(survey.HERE/'NEOW.json',dict(original=native,games=rows,projection=sha(survey.HERE/'neow.py')))
    print(len(rows),sum(r['n'] for r in rows))
if __name__=='__main__':main()
