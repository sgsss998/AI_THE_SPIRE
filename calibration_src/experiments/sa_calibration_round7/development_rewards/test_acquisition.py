from experiments.sa_calibration_round6.reference import read
from experiments.sa_calibration_round7.development_rewards import original,verify,survey

def test_literal_relic_id_disambiguates_winged_greaves():
    r=original.capture()
    assert r==read(survey.HERE/'RULES.json') and r['increment']['WING_BOOTS']['counter']==4

def test_both_ectoplasm_purses_leave_wallet_unchanged():
    entry=next(t for t in survey.cases() if t[1]['seed']==6252756528299475402)
    trace=verify.run(entry)['paths']
    pair=next(b for b in trace if [x['op'] for x in b]==['gold','returned','leave'])
    assert pair[0]['physical'][1]==18 and pair[1]['physical'][1]==40
    assert pair[0]['wallet']==pair[1]['wallet']==pair[2]['wallet']
