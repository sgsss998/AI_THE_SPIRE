"""Archive the very first completed wide comparison of a finished development recording."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from ..background_native import archive,adjudicate
from .. import campaign

def run(root,replay):
    folder=root/'recording'
    data=campaign.read(replay/'COMPARISON.json')
    terminal=campaign.read(folder/'RESULT.json')
    start=campaign.read(folder/'START_INPUT.json')
    if (not start['purpose'].startswith('pre-freeze development') or start['seed_argument'] is not None
            or terminal['status']!='natural_terminal' or data['journal_sha256']!=campaign.sha(folder/'ACTIONS.jsonl')
            or data['original_inputs']!=len(adjudicate.rows(folder/'ACTIONS.jsonl'))):
        raise ValueError('Development journal or terminal seal mismatch')
    raw=campaign.read(folder/'AUTOSAVE_SEED.json')
    end=terminal['terminal']['raw']['game_state']
    if raw['seed_set'] or (end['seed']%(1<<64))!=data['seed']:
        raise ValueError('A blank new original is required')
    original=folder/'COMPARISON.json'
    if original.exists() and original.read_bytes()!=(replay/'COMPARISON.json').read_bytes():
        raise ValueError('An earlier development comparison is already sealed')
    if not original.exists():original.write_bytes((replay/'COMPARISON.json').read_bytes())
    summary=dict(edition=data['edition'],seed=data['seed'],generated_by_original=True,original_seed_set=False,
        floor=end['floor'],hp=end['current_hp'],gold=end['gold'],native_steps=data['original_inputs'],
        paired=data['checked_original_inputs'],field_checks=data['field_group_checks'],first_difference=data['first_problem'],
        passed=data['passing_in_measured_scope'],comparison_sha256=campaign.sha(original),
        trace_sha256=campaign.sha(folder/'ACTIONS.jsonl'),official_holdout=False,
        original_seal_sha256=campaign.sha(folder/'RESULT.json'))
    campaign.write(root/'REPORT.json',summary)
    with TemporaryDirectory() as tmp:
        local=Path(tmp)/'sealed.tar.gz'
        archive.pack(folder,local)
        archive.portable_copy(local,root/(root.name+'-portable.tar.gz'))
    print(summary['native_steps'],summary['paired'],summary['floor'])
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('root',type=Path);p.add_argument('replay',type=Path)
    a=p.parse_args();run(a.root,a.replay)
