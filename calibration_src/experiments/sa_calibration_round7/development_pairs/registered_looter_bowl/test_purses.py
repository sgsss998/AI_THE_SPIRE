from . import capture,negative,paired,verify

def test_original_receipts_and_seeded_replays():
    verify.run()
def test_each_purse_and_health_alternative():
    for i in (1096,2499,3588):
        rows=paired.run(i,'bowl')
        assert rows[0]['menu'][:2]==[('stolen_gold',110),('gold',111)]
def test_reject_unverified_physical_receipts():
    for i in (1096,2499,3588):
        assert len(negative.run(i))==9
