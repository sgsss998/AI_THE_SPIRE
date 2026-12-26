from experiments.sa_calibration_round7.development_pairs.discovery_boundaries import classify,edition

def test_original_and_public_branches_select_every_exact_object():
    root=classify.HERE
    decks=classify.campaign.read(root/'DECKS.json')
    native=classify.campaign.read(root/'ORIGINAL.json')
    public=classify.campaign.read(root/'BRANCHES.json')
    assert public['candidate']==edition.interface_signature().state_sha256
    assert len(native['rows'])==51 and sum(row['bottle_updated'] for row in native['rows'])==1
    for deck,group in zip(decks,public['rows'],strict=True):
        assert deck['index']==group['index']
        branches=[row for row in native['rows'] if row['case']==group['index']]
        for original,new in zip(branches,group['branches'],strict=True):
            assert original['position']==new['physical_position'] and original['native_card']==new['card']
            assert bool(original['bottle_updated'])==new['bottled']
            assert new['refs']==deck['public_bottle_refs'] and len(new['clone_state_sha256'])==64
        assert deck['old_internal_bottle_refs']==[0,0,0,0] and deck['public_bottle_refs'][0]==2

def test_stop_is_a_real_development_counterexample():
    subset=classify.campaign.read(classify.HERE/'SURVEY.json')
    assert subset['camp']==[604,1053,1263]
    for case in classify.campaign.read(classify.HERE/'ROUTES.json')['cases']:
        assert case['repeat']['matched'] and len(case['inputs'])>case['original_inputs']
        assert not case['semantic_counts']
