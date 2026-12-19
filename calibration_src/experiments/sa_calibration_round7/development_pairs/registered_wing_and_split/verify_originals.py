"""Recompute the six-game matched-state summary from the complete original and public journals."""
from collections import Counter
import gzip
import json
from ..registered_emerald_comparison import archive
from .run import HERE,edition

def run():
    files=archive.campaign.files
    signed=edition.interface_signature()
    heart=files.read(HERE/'GYM_REPLAY.json')
    assert heart['edition']==signed.state_sha256 and heart['completed']==heart['planned']==837
    assert heart['first_difference'] is None and heart['terminal']['ending']=='heart_win'
    rows=[]
    for n in range(22,28):
        root=files.HERE/'background_native/development'/f'random{n:02}'/'recording'
        meta=files.read(root/'RESULT.json')
        launch=files.read(root/'START_INPUT.json');save=files.read(root/'AUTOSAVE_SEED.json')
        summary=files.read(HERE/f'originals/{n:02}.json')
        path=HERE/f'originals/{n:02}.json.gz'
        report=json.load(gzip.open(path))
        assert launch['seed_argument'] is None and not save['seed_set'] and meta['status']=='natural_terminal'
        assert int(save['seed'])%(1<<64)==summary['seed'] and signed.metadata()==report['signature']
        assert files.sha(path)==summary['full_sha256'] and files.sha(root/'ACTIONS.jsonl')==summary['source_sha256']==meta['trace_sha256']
        assert report['original_inputs']==report['checked_original_inputs']==len(report['rows'])
        assert report['natural_original'] and report['naturally_replayed'] and len(report['terminal_pairs'])==1
        terminal,=report['terminal_pairs']
        assert terminal['native']==terminal['model'] and terminal['native']['won']==bool(meta['terminal']['raw']['game_state']['screen_state']['victory'])
        assert report['field_group_checks']==sum(report['measured_fields'].values())
        diffs=report['unbound_or_different']
        assert summary['first_problem']==next(iter(diffs),None) and summary['passing_in_measured_scope']==(not diffs)
        rows.append(dict(original=n,seed=summary['seed'],inputs=report['original_inputs'],field_group_checks=report['field_group_checks'],
                         terminal=terminal['native'],unresolved=dict(Counter(d['kind'] for d in diffs)),
                         first=summary['first_problem'],raw=summary['source_sha256'],comparison=summary['full_sha256']))
    out=dict(signature=signed.state_sha256,observation=signed.observation_dimension,actions=signed.actions,
             source_games=len(rows),complete_replays=len(rows),clean=sum(not r['unresolved'] for r in rows),
             inputs=sum(r['inputs'] for r in rows),checks=sum(r['field_group_checks'] for r in rows),games=rows,
             fixed_heart=files.sha(HERE/'GYM_REPLAY.json'))
    files.write(HERE/'SIX_ORIGINALS.json',out)
    print(out['clean'],out['inputs'],out['checks'])
if __name__=='__main__':run()
