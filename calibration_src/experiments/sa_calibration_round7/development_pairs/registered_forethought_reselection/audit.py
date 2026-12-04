"""Seal the exact public comparator, native cases, independent Gym branches and unchanged out-of-scope findings."""
from . import paired,source
from ...background_native.offscreen_probe import RETAIL

def run():
    here=source.HERE;files=source.files
    current=here/'originals/22.json.gz';reference=source.parent.HERE/'originals/22.json.gz'
    old,new=map(paired.read,(reference,current));case=files.read(here/'CASE.json');checks=files.read(here/'PAIRED.json')
    assert checks['edition']==case['parent']==new['signature']['state_sha256']==old['signature']['state_sha256']
    assert len(old['rows'])==len(new['rows'])==255 and new['checked_original_inputs']==new['original_inputs']==255 and new['naturally_replayed']
    assert new['terminal_pairs']==old['terminal_pairs'] and new['field_group_checks']==old['field_group_checks']==4753
    assert checks['gym_terminal']==[0,66,29,14,1] and len(new['terminal_pairs'])==1
    terminal=new['terminal_pairs'][0];assert terminal['native']==terminal['model']=={'hp':0,'max_hp':66,'gold':29,'floor':14,'act':1,'won':False}
    assert new['journal_sha256']==old['journal_sha256']==case['journal']==checks['original_journal']
    for a,b in zip(old['rows'],new['rows'],strict=True):
        if a['index'] in (240,241):
            assert {k for k in a if a[k]!=b[k]}=={'action_review'}
            assert not any(b['action_review'][k] for k in ('unbound','missing','unmatched_model_actions'))
        else:assert a==b
    assert new['unbound_or_different']==[r for r in old['unbound_or_different'] if r['index']!=241]
    previous=[r for r in old['unbound_or_different'] if r['index']==241]
    assert [r['kind'] for r in previous]==['missing','unmatched_model_actions']
    rights=new['rows'][240]['action_review']['original_hand_controls']
    assert [x['action'] for x in rights]==[110,111,112,113,114,172,179]
    assert [(x['action'],x['model_instance']) for x in rights if x['card']=='Strike_G']==[(111,3),(114,2)]
    evidence=checks['branches'];names={'cycle','past','strike1','strike2','undo','mouse','mouse_strike','early'}
    assert set(evidence)==names
    witnesses={}
    for name,record in evidence.items():
        p=here/f'RETAIL_{name}.json.gz';trial=paired.read(p)
        assert record['original']==files.sha(p) and trial['source']==files.sha(here/'CASE.json') and trial['branch']==name
        assert trial['fixture_sources']=={'ForethoughtRoom.java':files.sha(here/'ForethoughtRoom.java')}
        assert trial['status']=='settled' and len(trial['rows'])==record['frames']
        if name in ('mouse','mouse_strike'):
            before,after=next((a,b) for a,b in zip(trial['rows'],trial['rows'][1:]) if a.get('op')=='mouse')
            assert before['command']=='click left 960 380 1' and before['witness']['hit']==[960,380] and not after['witness']['selected']
            assert after['witness']['hand'][-1]==before['witness']['selected'][0]
        if name=='undo':assert trial['rows'][-1]['ui']=='SETTINGS'
        if name in ('past','early'):assert any(r.get('changed') is False and r['elapsed_original_updates']>=100 for r in trial['rows'])
        witnesses[name]=dict(sha256=record['original'],states=record['frames'],negatives=record['negatives'])
    assert {'different card in play','swapped same-face UUIDs'}<=set(witnesses['cycle']['negatives'])
    assert checks['original_inputs']==255 and case['oracle'][1]['data']['from_bottom']==0
    root=here.parent;dependencies={n:files.sha(p) for n,p in {
        'unseeded_native_archive':root/'registered_emerald_comparison/ORIGINAL_RANDOM22.tar.gz',
        'baseline_native_replay':reference,
        'independent_model_observations':root/'registered_round22_original/MODEL_22.json',
        'input_constructor':root/'event_deck_selection/live.py',
        'public_selection_runtime':here.parents[1]/'combat_edges/last_stops/choices/session.py',
        'public_selection_physical_reader':here.parents[1]/'combat_edges/last_stops/choices/physical.cpp',
        'public_selection_reorder':here.parents[3]/'experiments/policy_setup_confirmation/session.py',
        'previous_original_comparator':root/'registered_rewards_and_guardian/originals.py'}.items()}
    assert dependencies['unseeded_native_archive']==case['archive'] and dependencies['baseline_native_replay']==case['source_replay'] and dependencies['independent_model_observations']==case['model_input']
    local=('controls.py','integration.py','source.py','model.py','ForethoughtRoom.java','peer.py','original.py','paired.py','audit.py',
           'CASE.json','PAIRED.json','originals/22.json','originals/22.json.gz',*(f'RETAIL_{n}.json.gz' for n in sorted(names)))
    output=dict(interface=checks['edition'],sources={n:files.sha(here/n) for n in local},inputs=dependencies,original_game=RETAIL,
        original_seed=case['seed'],gym_seed=checks['gym_seed'],source_journal_sha256=case['journal'],original_archive=case['archive'],
        scope='Original keyboard and selected-card click in an empty-belt, unupgraded single-card Forethought on the registered game screen. Anchor all original UUIDs and model combat instance IDs when still unselected.',
        registered_commands=rights,original_controls=witnesses,controlled_snapshots=sum(x['states'] for x in witnesses.values()),
        natural_original_confirmation=case['oracle'][1]['data'],completed_inputs=255,field_group_checks=4753,terminal=terminal,
        native_and_public_endpoint_equal=True,unchanged_original_rows=253,changed_rows=[240,241],old_missing=previous,
        other_findings_preserved=len(new['unbound_or_different']),all_other_rows_equal=True,
        full_game_passing_in_measured_scope=new['passing_in_measured_scope'],public_gym_changed=False)
    assert not output['full_game_passing_in_measured_scope']
    files.write(here/'PUBLISH.json',output)
    print(files.sha(here/'PUBLISH.json'),output['controlled_snapshots'],output['other_findings_preserved'],flush=True)
if __name__=='__main__':run()
