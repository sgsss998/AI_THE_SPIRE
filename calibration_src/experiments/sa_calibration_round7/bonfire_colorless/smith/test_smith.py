from experiments.sa_calibration_round6.reference import read
from experiments.sa_calibration_round7.bonfire_colorless.smith import sample,verify

def test_all_recorded_physical_branches():
    retail=read(sample.HERE/'ORIGINAL.json');done=read(sample.HERE/'RESULT.json')['branches']
    assert len(done)==49
    for row in retail['rows']:
        paths=[r for r in done if r['seed']==row['seed']]
        assert set(row['positions'])=={r['position'] for r in paths} and all(r['options']==row['positions'] and r['reached_map'] for r in paths)
        assert {r['position']:r['card'] for r in paths}==dict(zip(row['positions'],row['faces'],strict=True))
    assert sum(r['bottled'] for r in done)==1

def test_bottled_neutralize_from_opening():
    row=next(r for r in sample.jobs() if r['seed']==5145830990910794758)
    result=verify.branch((row,9))
    assert result['card']=='Neutralize' and result['bottled'] and result['position']==12 and result['bottle_refs']==(2,13,0,0)
