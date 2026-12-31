"""Check the first actual checkpoint of both concurrent runners, including their process initial states."""
import gzip
import json
import sqlite3
from . import campaign, cohorts, edition, worker

DEV_NAME='development-physical-act-four-200'

def run():
    signature=edition.interface_signature().metadata()
    dev=campaign.files.RUNS/DEV_NAME
    fixed=campaign.files.HERE/'regression'/signature['state_sha256']
    registration=campaign.files.read(dev/'manifest.json')
    previous=cohorts.read_source(registration['replay_cohort'])
    env=campaign.environment(edition.__name__)
    assert registration['environment']==env and registration['jobs']==previous['jobs']
    assert env['interface']==signature
    fixed_manifest=campaign.files.read(fixed/'process-manifest.json')
    assert fixed_manifest['interface']==signature and fixed_manifest['runner_sources']==env['runner_sources']
    assert len(fixed_manifest['jobs'])==704
    db=sqlite3.connect((dev/'progress.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)
    try:
        row=json.loads(db.execute('SELECT data FROM episodes WHERE idx=0').fetchone()[0])
    finally:
        db.close()
    selected=registration['jobs'][0]
    assert row['determinism']['matched'] and row['seed']==selected['seed']
    process_trace=campaign.receipt(row,selected)
    assert process_trace==row['audited_process_sha256']
    with gzip.open(fixed/'process-checkpoints'/'0000.json.gz','rt') as stream:
        checkpoint=json.load(stream)
    sample=checkpoint['row']
    assert checkpoint['index']==0 and sample['repeat']['matched'] and fixed_manifest['jobs'][0]['index']==0
    assert sample['process_rng']['process_initial_words']==fixed_manifest['jobs'][0]['initial_words']
    results=dict(signature=signature,actual_workers=[worker.worker.__module__+'.worker',worker.fixed_play.__module__+'.fixed_play'],
        development=dict(seed=row['seed'],process=selected['process_rng'],decisions=len(row['actions']),receipt=process_trace,repeat=row['determinism']),
        fixed=dict(seed=sample['seed'],process=fixed_manifest['jobs'][0],decisions=len(sample['actions']),repeat=sample['repeat']),
        registered_development=200,registered_fixed=704,historical_registry=cohorts.SOURCES)
    campaign.files.write(campaign.HERE/'STARTED.json',results)
    campaign.files.write(campaign.HERE/'ENVIRONMENT.json',env)
if __name__=='__main__':run()
