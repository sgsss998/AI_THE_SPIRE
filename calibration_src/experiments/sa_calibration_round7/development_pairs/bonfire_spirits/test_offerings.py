from experiments.sa_calibration_round7.development_pairs.bonfire_spirits import edition,sources,verify

def test_original_and_simulator_select_the_same_object_and_grant_the_same_reward():
    archive=sources.campaign.read(sources.HERE/'BRANCHES.json')
    assert archive['signature']==edition.interface_signature().state_sha256
    decks={d['index']:d for d in sources.campaign.read(sources.HERE/'DECKS.json')}
    original=sources.campaign.read(sources.HERE/'ORIGINAL.json')['cases']
    assert len(original)==53
    for sample in archive['rows']:
        index=sample['index'];cases=[r for r in original if r['index']==index]
        assert [r['deck_position'] for r in sample['branches']]==decks[index]['slots']
        for native,sim in zip(cases,sample['branches'],strict=True):
            assert (native['position'],native['card'])==(sim['deck_position'],sim['card'])
            assert [native['hp'],native['maximum']]==sim['after'][:2] and native['spirit_poop']==sim['spirit_poop_gained']
            assert native['bottle_positions']==[int(r)-1 for r in sim['bottles'] if r]
            assert not decks[index]['cards'][native['position']]['bottled']
            if index==1385:
                i=decks[index]['relics'][::2].index(verify.session.shrine.DOLL)
                assert native['doll_counter']+1==decks[index]['relics'][2*i+1]

def test_examples_are_full_runs_and_keep_the_registered_start():
    report=sources.campaign.read(sources.HERE/'ROUTES.json')
    assert report['signature']==edition.interface_signature().state_sha256
    for item,(_,job,inputs) in zip(report['cases'],sources.cases(),strict=True):
        assert job['seed']==item['seed'] and item['actions'][:len(inputs)]==inputs
        assert item['reason']=='loss' and item['repeat']['matched'] and not item['partial'] and not item['semantic']

def test_curse_object_and_both_bottled_positions_with_live_kernel():
    decks=sources.campaign.read(sources.HERE/'DECKS.json')
    for d,case in [(decks[0],'Pain'),(decks[2],'Strike_G')]:
        choice=next(j for j,pos in enumerate(d['slots']) if d['cards'][pos]['native']==case)
        actual=verify.branch(d,choice)
        assert actual['spirit_poop_gained']==(case=='Pain') and actual['card']==case
