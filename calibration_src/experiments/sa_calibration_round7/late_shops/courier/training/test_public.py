from copy import deepcopy
import json
import gzip
from struct import pack,unpack
from pathlib import Path
import pytest
from . import admission,geometry,process
from . import fixed_evidence
from .candidate import wrap
from .... import physical_cards_and_bronze as parent,courier_process_sales as actual
HERE=Path(__file__).parent
def read(k):return json.loads((HERE/k).read_text())
def test_unknown_and_exact_128bit_state():
    for a,b in ((1,0),(0,1),(2**64-1,2**64-1),(2**64-1,0)):
        for pitch in (True,False):
            encoded=process.vector((a,b),pitch);roundtrip=unpack('<9f',pack('<9f',*encoded))
            assert process.decode(roundtrip)==((a,b),pitch)
    assert process.decode(process.UNKNOWN)==(None,None)
    for bad in ((0,)*9,(65536,)+(0,)*7+(1,),(1,)+(0,)*7+(-1,)):
        with pytest.raises(ValueError):process.decode(bad)
    with pytest.raises(ValueError):process.vector((0,0),False)

def test_empirical_branches_and_shop_purchase():
    d=read('PUBLIC.json')
    for key in ('natural','audible','muted','changed_process'):
        r=d[key]['receipt'];assert r['price']==71 and r['settled_gold']==178-71+9 and r['new_price']==63
    assert d['natural']['receipt']==d['audible']['receipt']
    assert d['audible']['receipt']['replacement']=='Eviscerate' and d['muted']['receipt']['replacement']=='Dash' and d['changed_process']['receipt']['replacement']=='Heel Hook'
    assert d['natural']['initial']==list(process.UNKNOWN) and d['natural']['post']==list(process.UNKNOWN)
    r=read('SWEEP.json');assert len(r)==44 and all(q['bought'] for q in r)

def test_parent_coordinates_and_independent_manifest():
    a=parent.interface_signature();b=actual.interface_signature()
    first,second=geometry.describe(a),geometry.describe(b)
    assert first.actions==second.actions and first.extra_at==second.extra_at and geometry.smoke_offset(first)==geometry.smoke_offset(second)
    assert second.width==first.width+9 and b.state_sha256!=a.state_sha256 and b.action_source_sha256!=a.action_source_sha256
    r=read('BATCH.json');p=r['process_rng']
    job={'seed':r['seed'],'process_rng':{'source':p['source'],'initial_words':list(p['process_initial_words']),'shop_pitch':p['audible_purchase']}}
    admission.check_process(r,job)
    fake=deepcopy(job);fake['process_rng']['initial_words'].reverse()
    with pytest.raises(ValueError):admission.check_process(r,fake)

def test_public_gate_returns_checked_acts_and_rejects_mismatched_fixed_words():
    folder=HERE.parents[2]/'runs/discovery-courier-200-v70'
    with gzip.open(folder/'shard-0000.jsonl.gz','rt') as stream:
        batch=json.loads(next(stream))
    state=batch['process_rng'];job=json.loads((folder/'manifest.json').read_bytes())['jobs'][0]
    assert admission.verify_episode(batch,job,geometry.describe(actual.interface_signature()))=={'act1'}
    registered=dict(seed=batch['seed'],initial_words=job['process_rng']['initial_words'],shop_pitch=state['audible_purchase'])
    receipt=dict(seed=batch['seed'],trace_sha256=batch['trace_sha256'],process_rng=state,repeat=dict(
        matched=True,trace_sha256=batch['trace_sha256'],process_initial_words=state['process_initial_words']))
    fixed_evidence.check_row(receipt,registered)
    failed=deepcopy(receipt)
    failed['repeat']['process_initial_words'].reverse()
    with pytest.raises(ValueError):fixed_evidence.check_row(failed,registered)
