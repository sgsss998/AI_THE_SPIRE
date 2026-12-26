"""Pin the original archive, three fresh full-length reproductions, waits and signed replay."""
from pathlib import Path
from . import compare,edition,model,original,paired,receipts,source,timers
from ...background_native.offscreen_probe import RETAIL
HERE=source.HERE;files=source.files
def run():
    upstream=model.parent.HERE/'originals/23.json.gz'
    before=paired.read(upstream);after=paired.read(HERE/'originals/23.json.gz');case=files.read(HERE/'SOURCE.json')
    assert before['signature']['state_sha256']==case['edition']==edition.base.interface_signature().state_sha256
    assert after['signature']['state_sha256']==edition.interface_signature().state_sha256 and after['journal_sha256']==before['journal_sha256']==case['journal']
    initial=set((r['index'],r.get('phase'),r['kind']) for r in before['unbound_or_different'])
    assert initial=={(92,'after','uncertain_corpse_powers'),(93,'before','uncertain_corpse_powers'),(114,None,'unmatched_model_actions'),(132,'after','uncertain_corpse_powers')}
    assert before['unbound_or_different']==case['old_findings'] and files.sha(upstream)==case['baseline']
    assert after['unbound_or_different']==[] and after['passing_in_measured_scope'] and after['naturally_replayed']
    assert after['checked_original_inputs']==after['original_inputs']==before['checked_original_inputs']==132
    assert before['field_group_checks']==after['field_group_checks']==2452 and before['terminal_pairs']==after['terminal_pairs']
    diffs={x['index']:sorted(k for k in set(x)|set(y) if x.get(k)!=y.get(k)) for x,y in zip(before['rows'],after['rows'],strict=True) if x!=y}
    assert diffs=={92:['after'],93:['action_review','before','incidental_actions','offered'],114:['action_review','incidental_actions'],132:['after']},diffs
    for i in (93,114):assert after['rows'][i-1]['incidental_actions']==[['observed_struck_creature_timer_elapsed',223]]
    b=files.read(HERE/'MODEL.json');m=files.read(HERE/'FIXED_MODEL.json')
    assert b['source']==m['source']==case['baseline'] and b['edition']==case['edition'] and m['edition']==after['signature']['state_sha256']
    tracks=files.read(HERE/'PAIRED.json');assert tracks['signature']==after['signature']['state_sha256'] and tracks['original_inputs']==132
    branches={}
    for name,r in tracks['branches'].items():
        obj=paired.read(HERE/f'ORIGINAL_{name}.json.gz');assert obj['original_journal']==case['journal'] and r['original']==files.sha(HERE/f'ORIGINAL_{name}.json.gz')
        assert obj['source']==RETAIL and obj['status']=='settled' and obj['prefix']==132
        assert len(r['rejected'])==4 and r['terminal']==[0,66,66,7,1]
        if name=='immediate':assert not r['waits']
        else:assert [z['operation'] for z in r['waits']]==['wait_discard_landing',receipts.OP]*2
        branches[name]=dict(original=r['original'],rendered_updates=len(obj['updates']),retail_jar=obj['source'],cast_and_fade=r['trace'],
                            original_commands_replayed=obj['prefix'],waits=r['waits'],negative_controls=r['rejected'])
    assert set(branches)=={'immediate','hold','split'}
    artifact_names=['source.py','original.py','peer.py','model.py','timers.py','edition.py','controls.py','compare.py','elapsed.py','receipts.py','paired.py','audit.py',
            'SOURCE.json','MODEL.json','FIXED_MODEL.json','PAIRED.json','originals/23.json','originals/23.json.gz',
            *(f'ORIGINAL_{n}.json.gz' for n in branches)]
    paths={'original_archive':HERE.parent/'registered_emerald_comparison/ORIGINAL_RANDOM23.tar.gz','baseline_original_report':upstream,
           'retail_tick_observer':HERE.parent/'registered_fungi_wait/Observe.java','discard_observer':HERE.parent/'registered_liquid_return_family/soul.py',
           'original_replay_signature':Path(original.native.branch_peer.__file__),'original_game_runner':Path(original.live.__file__),
           'registered_flight_encoding':Path(timers.souls.__file__),'physical_card_access':Path(timers.piles.__file__),
           'registered_wheel_controls':Path(compare.wheel.__file__),'registered_grid_controls':Path(compare.previous.__file__)}
    result=dict(parent=case['edition'],signature=after['signature']['state_sha256'],original_jar=RETAIL,seed=case['seed'],journal=case['journal'],
        files={n:files.sha(HERE/n) for n in artifact_names},sources={k:files.sha(v) for k,v in paths.items()},
        original_inputs=132,field_groups=2452,prior_findings=case['old_findings'],remaining=after['unbound_or_different'],exact_changed_rows=diffs,
        unchanged_rows=128,terminal=after['terminal_pairs'],positive_branches=branches,
        scope='The actual lethal Strike on the poisoned Red Louse alongside a live Green Louse, or the weakened third actor in the four-gremlin formation. The physical discarded card lands before the creature loses its displayed status. At player defeat, preserve the two already empty Sneaky Gremlin rows only when they are independently bound to the same retired slots.')
    files.write(HERE/'PUBLISH.json',result);print(result['signature'],files.sha(HERE/'PUBLISH.json'),[(k,v['rendered_updates']) for k,v in branches.items()],flush=True)
if __name__=='__main__':run()
