import pytest
from experiments.sa_calibration_round7.combat_edges.last_stops.choices import original, verify

@pytest.mark.parametrize("case",[(5000040,(0,7)),(5000040,(7,0)),(6000024,(2,)),(6000029,(1,)),(6000029,(2,))])
def test_physical_card_selection_and_stale_input(case):
    result=verify.run_one(case)
    assert result['actual_instances'] and result['trace']

def test_retail_double_cards_and_costs():
    assert original.run()['original_double_selections']==328
