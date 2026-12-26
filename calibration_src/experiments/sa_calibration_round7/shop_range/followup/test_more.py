from collections import Counter
from experiments.sa_calibration_round6.reference import read
from experiments.sa_calibration_round7.shop_range.followup import verify

def test_cancel_reopens_same_merchant_and_can_commit_later():
    case=next(j for j in verify.jobs() if j[3]==173)
    result=verify.one(case)
    assert result['details']['paid_once_on_second_attempt']>0

def test_native_pool_and_physical_belt_and_card_examples():
    native=read(verify.HERE/'ORIGINAL.json');assert len(native['ordered'])==len({p['wire'] for p in native['ordered']})==33
    t=read(verify.HERE/'TRANSACTIONS.json')['rows']
    assert Counter(q['op'] for q in t)=={'r7_cancel_offer':14,'r7_grid_drop':6,'r7_brew':5,'r7_extra_stock':12}
    assert all(all(q['details']['belt_after'][:2]) for q in t if q['op']=='r7_brew')
    assert all(q['details']['battle_orbs']==1 for q in t if q['details'].get('relic')=='PRISMATIC_SHARD')

def test_three_strategies_start_on_new_seeds():
    fresh=read(verify.HERE/'CROSSCHECK.json');policy=read(verify.HERE/'POLICIES.json')
    assert len(fresh['games'])==43 and sum(len(r['cases']) for r in fresh['games'])==372
    assert not any(c['gaps'] for r in fresh['games'] for c in r['cases'])
    assert {r['seed'] for r in fresh['games']}=={r['seed'] for r in policy['results']}
    assert sum(r['old']['shop'] for r in policy['results'])==199 and all(r['new']['shop']==0 for r in policy['results'])
