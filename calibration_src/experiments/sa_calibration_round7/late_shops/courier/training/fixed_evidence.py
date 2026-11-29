"""Verify the fixed cohort's independent initial states, identities and repeated public trajectories."""

import gzip
import json
from pathlib import Path

from .... import regression
from ....acceptance import gate as acceptance
from . import campaign, fixed704, process


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_row(row, job):
    ledger = row['process_rng']
    repeat = row['repeat']
    require(job['seed'] == row['seed'] == ledger['game_seed'], 'Fixed regression game seed changed')
    require(ledger['source'] == 'synthetic_process' and ledger['seed_only_exact_original'] is False,
            'Incorrect source for the fixed process state')
    words = job['initial_words']
    require(ledger['process_initial_words'] == words == repeat['process_initial_words'],
            'The two fixed runs did not use the registered process state')
    require(type(job['shop_pitch']) is bool and ledger['audible_purchase'] is job['shop_pitch'],
            'The fixed run changed the registered purchase sound condition')
    process.vector(words, job['shop_pitch'])
    trace = row['trace_sha256']
    require(acceptance.SHA.fullmatch(trace) and repeat['matched'] is True and repeat['trace_sha256'] == trace,
            'The repeated fixed trajectory is missing or different')


def verify(project, edition_name, signature):
    directory = project / 'experiments/sa_calibration_round7/regression' / signature['state_sha256']
    manifest = directory / 'process-manifest.json'
    archive = directory / 'games.jsonl.gz'
    meta = acceptance.read(manifest)
    summary = acceptance.read(directory / 'RESULT.json')
    require(meta['edition'] == summary['edition'] == edition_name and meta['interface'] == summary['interface'] == signature,
            'Fixed regression used a different release')
    require(meta['runner_sha256'] == acceptance.hashfile(Path(fixed704.__file__)),
            'Different prover produced the fixed regression')
    source = project / regression.PARENT.relative_to(regression.HERE.parents[1]) / 'regression/RESULT.json'
    require(meta['reference_sha256'] == summary['reference_sha256'] == acceptance.hashfile(source),
            'Fixed regression changed its original seed list')
    original_jobs = acceptance.read(source)['records']
    jobs = meta['jobs']
    require(len(jobs) == len(original_jobs) == 704 and len({job['seed'] for job in jobs}) == 704,
            'Fixed cohort is incomplete or duplicates game seeds')
    require(acceptance.hashfile(manifest) == summary['registration_sha256'] and
            acceptance.hashfile(archive) == summary['archive_sha256'], 'Fixed evidence hashes changed')
    states = set()
    ends = {}
    partial_games = 0
    with gzip.open(archive, 'rt') as stream:
        for i, (line, job, raw) in enumerate(zip(stream, jobs, original_jobs, strict=True)):
            require(job['index'] == i and job['seed'] == raw['seed'] and
                    job['initial_words'] == campaign.words(meta['process_master'], i),
                    'Fixed job does not agree with its original input registration')
            row = json.loads(line)
            check_row(row, job)
            require(row['cap'] == raw['cap'] and row['previous_action_sha256'] == raw['action_sha256'] and
                    row['action_sha256'] == regression.digest(row['actions']), 'Historic cap or actual action record changed')
            require(all(type(action) is int and 0 <= action < signature['actions'] for action in row['actions']),
                    'Fixed action outside the release vocabulary')
            states.add(tuple(job['initial_words']))
            ends[row['reason']] = ends.get(row['reason'], 0) + 1
            partial_games += bool(row['incomplete_action_sets'])
    require(len(states) == summary['n_independent_process_initial_states'] ==
            summary['identical_full_state_repeats'] == 704, 'Missing a fixed initial state or repeat')
    return dict(games=len(states), repeated_state_trajectories=len(states),
                manifest_sha256=summary['registration_sha256'], archive_sha256=summary['archive_sha256'],
                outcomes=ends, partial_menus_in_games=partial_games)
