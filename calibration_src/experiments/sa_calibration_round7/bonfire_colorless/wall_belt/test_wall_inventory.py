from experiments.sa_calibration_round6.reference import read
from experiments.sa_calibration_round7.bonfire_colorless.wall_belt.verify import HERE
from experiments.sa_calibration_round7.bonfire_colorless.wall_belt.candidate import interface_signature

def test_actual_original_permissions_and_physical_discard():
    result=read(HERE/'RESULT.json')
    assert result['version']==interface_signature().state_sha256
    rows=result['branches']
    assert len(rows)==30 and len({(q['seed'],q['step']) for q in rows})==27
    for q in rows:
        expected=q['before'][:];expected[q['slot']]=0
        assert q['before'][q['slot']] and q['after']==expected and q['reached_map']
    assert len(result['native'])==3
    for case in result['native']:
        assert len(case['frames'])==3 and all(not p[1] and p[2]==(p[0]!='Potion Slot') for frame in case['frames'] for p in frame['potions'])
