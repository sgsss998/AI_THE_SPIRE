from experiments.sa_calibration_round7.development_pairs.city_boundaries import capture,edition

def test_original_methods_and_all_physical_choices():
    original=capture.campaign.read(capture.HERE/'ORIGINAL.json')['measured']
    assert original['SPORES']==[6,2,54,13] and original['SPORES_LAST']==[0]
    assert original['SHIV']==[4,18,2,0] and original['HORN']==[1,1,33,13]
    assert original['EXCLUSIONS']==[4,9] and original['THORNS']==[0,3,3,0]
    archive=capture.campaign.read(capture.HERE/'BRANCHES.json')
    assert archive['signature']==edition.interface_signature().state_sha256
    for group in archive['rows']:
        assert group['old']==['death_boundary_unknown'] and group['source']['complete']
        actions={row['action'] for row in group['branches']}
        assert actions==set(group['source']['next_actions'])
        assert len(actions)==len({row['physical_action'] for row in group['branches']})
        assert all(len(row['physical_state_sha256'])==64 for row in group['branches'])

def test_routes_extend_v76_with_registered_process_state():
    archive=capture.campaign.read(capture.HERE/'ROUTES.json')
    assert archive['signature']==edition.interface_signature().state_sha256
    for row in archive['cases']:
        original=capture.campaign.read(capture.HERE/f"{row['seed']}.json")
        assert row['inputs'][:len(original['actions'])]==original['actions']
        assert row['repeat']['matched'] and len(row['inputs'])>len(original['actions'])
