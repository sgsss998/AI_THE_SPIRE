"""Count what the independent original recordings actually exercised on the 3652-field model."""
from collections import Counter
from experiments.sa_calibration_round6.fresh.replay import mechanics
from ... import campaign
from ...background_native.development_start import HERE as NATIVE
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state import full
from . import observer,prefix

def measured_original(folder,inputs,through):
    result=campaign.read(folder/'RESULT.json')
    journal=prefix.journal(folder/'ACTIONS.jsonl')
    assert len(journal)==inputs and campaign.sha(folder/'ACTIONS.jsonl')==result['trace_sha256']
    assert result['status']=='natural_terminal'
    states=mechanics(journal,[dict(index=i,status='public_action') for i in range(1,through+1)])
    end=result['terminal']['raw']['game_state']
    return dict(seed=end['seed']%(1<<64),floor=end['floor'],hp=end['current_hp'],journal=result['trace_sha256'],
                original=inputs,consecutive_verified_actions=through,
                situations={name:dict(original=len(x['original_indices']),paired=len(x['officially_replayed_indices'])) for name,x in states.items()})

def run(last):
    assert last in (7,8,9)
    root=observer.HERE.parents[1]
    parents=(root/'development_pairs/joint_choices/INSTANCE_SIX.json',
             root/'deep_state/historical_routes/current/build_paths/late_branches/nightmare_state/FULL_ORIGINAL7.json')
    sig=full.interface_signature().metadata()
    table=[]
    for source in parents:
        check=campaign.read(source)
        assert check['signature']==sig
        for game in check['cases']:
            i=game['game']
            result=measured_original(NATIVE/'development'/f'random{i:02d}'/'recording',game['inputs'],game['inputs'])
            assert game['seed']==result['seed'] and game['reason']=='loss' and game['worker_geometry']['observation']==3652
            table.append(dict(game=i,**result,groups=game['original_groups'],checked=game['inputs'],matched=True,first_problem=None))
    for i in range(8,last+1):
        folder=NATIVE/'development'/f'random{i:02d}'/('charm01' if i==8 else 'recording')
        report=campaign.read(folder/'COMPARISON.json')
        assert report['signature']==sig
        issue=report['first_problem']
        clean=report['checked_original_inputs'] if not issue else max(0,min(report['checked_original_inputs'],issue['index']-1))
        result=measured_original(folder,report['original_inputs'],clean)
        assert result['seed']==report['seed']
        table.append(dict(game=i,**result,groups=report['field_group_checks'],checked=report['checked_original_inputs'],
                          matched=report['passing_in_measured_scope'],first_problem=issue))
    assert [r['game'] for r in table]==list(range(1,last+1))
    summary={}
    for name in table[0]['situations']:
        original=sum(r['situations'][name]['original'] for r in table)
        verified=sum(r['situations'][name]['paired'] for r in table)
        summary[name]=dict(original=original,consecutive_verified=verified,
                           verified_in_games=sum(r['situations'][name]['paired']>0 for r in table))
    output=dict(edition=full.__name__,signature=sig['state_sha256'],all=len(table),
            completely_matched=sum(r['matched'] for r in table),original_actions=sum(r['original'] for r in table),
            measured_field_groups=sum(r['groups'] for r in table),distinct_fresh_seeds=len({r['seed'] for r in table}),
            situations=summary,games=table)
    campaign.write(observer.HERE/f'COVERAGE_{last}.json',output)
    print(output['all'],output['completely_matched'],output['original_actions'],summary,flush=True)
if __name__=='__main__':
    import sys
    run(int(sys.argv[1]))
