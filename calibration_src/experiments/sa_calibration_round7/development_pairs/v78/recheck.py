"""Recheck unresolved old decisions in full games using their original, independently registered shop process."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from collections import Counter
import json
from ... import campaign, returned_shop_and_card_identity as edition
from ..v77 import campaign as runner
from ..rescore import score

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'process-recheck-v57-10000-v76'
OUTPUT = HERE / 'previously_flagged'

def replay(row):
    _, data = runner.worker(row['job'], edition.__name__, 2000)
    return score(json.loads(data))

def run(workers):
    prior = campaign.read(SOURCE / 'RESULT.json')
    manifest = campaign.read(SOURCE / 'manifest.json')
    if campaign.sha(SOURCE / 'manifest.json') != prior['manifest_sha256']:
        raise ValueError('The registered source changed')
    jobs = {job['seed']:job for job in manifest['jobs']}
    OUTPUT.mkdir(exist_ok=True)
    registered = dict(source_result=campaign.sha(SOURCE / 'RESULT.json'), source_manifest=prior['manifest_sha256'],
                      version=runner.environment(edition.__name__), jobs=[jobs[r['seed']] for r in prior['remaining']])
    path = OUTPUT / 'manifest.json'
    if path.exists() and registered != campaign.read(path):
        raise ValueError('Existing output belongs to a different run')
    campaign.write(path, registered)
    pending, results = [], []
    for old, job in zip(prior['remaining'], registered['jobs'], strict=True):
        source = campaign.read(SOURCE / f"{job['index']}.json")
        if source['after'] != old or source['job'] != job:
            raise ValueError('The old finding changed')
        target = OUTPUT / f"{job['index']}.json"
        if target.exists():
            saved = campaign.read(target)
            if saved['job'] != job or saved['before'] != old or saved['after']['seed'] != job['seed']:
                raise ValueError('Cached evidence belongs to another game')
            results.append(saved)
        else:
            pending.append(dict(job=job,before=old))
    with ProcessPoolExecutor(workers) as pool:
        for row, after in zip(pending, pool.map(replay, pending), strict=True):
            if after['seed'] != row['job']['seed'] or after['strategy'] != row['job']['strategy']:
                raise ValueError('Wrong replay output')
            row['after'] = after
            campaign.write(OUTPUT / f"{row['job']['index']}.json", row)
            results.append(row)
    clean = [r for r in results if r['after']['reason'] in campaign.TERMINAL and not r['after']['flagged']]
    campaign.write(OUTPUT / 'RESULT.json', dict(source=registered['source_result'], manifest_sha256=campaign.sha(path),
                   previous_findings=len(results), clean=len(clean), repeated=sum(r['after']['repeat'] for r in results),
                   reasons=dict(Counter(r['after']['reason'] for r in results)), remaining=sorted(r['job']['index'] for r in results if r not in clean)))
    print(len(results), len(clean), flush=True)

if __name__=='__main__':
    cli = ArgumentParser()
    cli.add_argument('--workers',type=int,default=2,choices=range(1,9))
    run(cli.parse_args().workers)
