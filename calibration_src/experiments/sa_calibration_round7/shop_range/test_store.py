from collections import Counter
from experiments.sa_calibration_round6.reference import read,sha
from experiments.sa_calibration_round7.shop_range import verify
from experiments.sa_calibration_round7.shop_range.audit import HERE


def test_purchase_drink_and_blocked_purchase_each_start_from_the_old_route():
    results=read(HERE/'BRANCHES.json')['rows']
    chosen={}
    for record in results:
        chosen.setdefault(record['op'],(record['seed'],record['step'],record['page'],record['action']))
    replay={ (seed,len(seq),page,a):(seed,seq,page,a) for seed,seq,page,a in verify.delta()}
    for op,ref in chosen.items():
        result=verify.one(replay[ref])
        assert result['op']==op and result['continued'] in ('SHOP_ROOM','DELEGATED')
        if op=='r7_relic':assert result['gold'][0]-result['gold'][1]==result['quoted']
        elif op=='r7_drink':assert result['hp'][1][1]-result['hp'][0][1]==5
        else:assert result['potions'][0]==result['potions'][1] and result['gold'][0]==result['gold'][1]


def test_retail_rule_and_all_new_buttons_are_reproducible():
    r=read(HERE/'BRANCHES.json');assert r['shop_decisions']==676 and (r['before_gaps'],r['after_gaps'])==(376,11)
    assert all(sha(HERE/path)==sig for path,sig in r['sources'].items())
    assert Counter(row['op'] for row in r['rows'])=={'r7_relic':69,'r7_drink':14,'r7_sozu':4}
    assert len(verify.delta())==len(r['rows'])
    assert len(read(HERE/'ORIGINAL.json')['live_shop_pages'])==8


def test_remaining_effects_stay_explicit_at_their_source():
    rows=[c for game in read(HERE/'CANDIDATE.json') for c in game['cases'] if c['gaps']]
    assert Counter(m[3] for c in rows for m in c['missing_affordable'])=={'WAR_PAINT':2,'ORRERY':1,'PRISMATIC_SHARD':1}
    assert sum('ENTROPIC_BREW' in c['belt'] for c in rows)==5
    assert sum(c['page'].startswith('SHOP_GRID') for c in rows)==2
