"""Start one blank-seed retail development game or compare its sealed recording again."""
from argparse import ArgumentParser
import json
from types import SimpleNamespace

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import campaign
from ..background_native import development_start, hand_wire
from ..late_shops.courier.training import compare


def checked_original(path, edition, dev=False):
    report = compare.adjudicate(path, edition, dev)
    with (path/'ACTIONS.jsonl').open() as events:
        for line in events:
            row = json.loads(line)
            if row.get('wire_type') == 'private_purge_cancel' or row['command'] == 'key CANCEL':
                receipt = hand_wire.purge_cancel_receipt(row['before'], row['after'])
                if row['aid'] != 173 or row['command'] != 'key CANCEL' or not receipt or receipt != row.get('grid_receipt'):
                    raise ValueError('Original cancellation failed to restore the same cards and deck')
    return report


def start(name, edition):
    adapter = SimpleNamespace(adjudicate=checked_original, read=campaign.read)
    return bind(development_start.run, adjudicate=adapter)(edition, name)


def replay(name, edition):
    root = campaign.HERE/'background_native/development'/name
    path = root/'recording'
    registered = campaign.read(root/'development-edition.json')
    original = campaign.read(path/'RESULT.json')
    if original['status'] != 'natural_terminal' or registered['purpose'] != 'development-only':
        raise ValueError('A natural, retired original run is required before comparison')
    destination = campaign.HERE/'development_pairs'/('original-'+name)/edition.split('.')[-1]
    destination.mkdir(parents=True, exist_ok=True)
    report = checked_original(path, edition)
    campaign.write(destination/'COMPARISON.json', report)
    end = original['terminal']['raw']['game_state']
    first = report['first_problem']
    review = dict(edition=edition, seed=report['seed'], original_seed_set=campaign.read(path/'AUTOSAVE_SEED.json')['seed_set'],
                  original_game=campaign.read(path/'START_INPUT.json')['original_game'], terminal_floor=end['floor'],
                  terminal_hp=end['current_hp'], terminal_gold=end['gold'], original_inputs=report['original_inputs'],
                  checked_inputs=report['checked_original_inputs'], field_groups=report['field_group_checks'],
                  natural_replay=report['naturally_replayed'], first_difference=first,
                  passed=report['passing_in_measured_scope'], journal_sha256=report['journal_sha256'],
                  comparison_sha256=campaign.sha(destination/'COMPARISON.json'), official_holdout=False)
    campaign.write(destination/'REVIEW.json', review)
    print({k:v for k,v in review.items() if k != 'first_difference'}, 'first',str(first)[:350],flush=True)
    return review


if __name__=='__main__':
    cli=ArgumentParser()
    cli.add_argument('mode',choices=('start','replay'))
    cli.add_argument('name')
    cli.add_argument('edition')
    args=cli.parse_args()
    if not args.name.isalnum():
        cli.error('Use a registered development name')
    (start if args.mode=='start' else replay)(args.name,args.edition)
