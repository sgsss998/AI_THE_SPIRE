from experiments.sa_calibration_round6.reference import read
from experiments.sa_calibration_round7.bonfire_colorless.library import sample,session

def test_all_natural_offers_origins_and_rng_endpoints():
    original=read(sample.HERE/'ORIGINAL.json')
    assert len(original['cases'])==3
    for prior,native in zip(read(sample.HERE/'INPUTS.json'),original['cases'],strict=True):
        names,end=session.expected(prior['start'])
        assert len(set(names))==20 and list(names)==native['game_cards']==prior['offers']
        assert list(end)==native['game_end']==prior['end']
        assert native['matches'] and native['random_matches']

def test_all_physical_rows_and_three_terminations():
    result=read(sample.HERE/'BRANCHES.json')
    for native in read(sample.HERE/'ORIGINAL.json')['cases']:
        rows=sorted((v['branch'] for v in result['rows'] if v['seed']==native['seed']),key=lambda v:v['picked'])
        assert [v['action'] for v in rows]==list(range(110,130))
        assert [v['card'] for v in rows]==native['game_cards'] and all(v['new_deck']==v['old_deck']+1 for v in rows)
        assert rows[0]['continuation']['hp']==0 and rows[0]['continuation']['floor']>rows[0]['map_floor']
