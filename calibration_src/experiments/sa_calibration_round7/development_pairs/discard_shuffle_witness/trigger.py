"""Identify pre-fix uncaught errors for individually registered routes."""
import json
from pathlib import Path
from ... import campaign,returned_shop_and_bowl_rewards as original
from ..v77 import campaign as runner
from ..v78.retained import HERE as OLD
from ..rescore import score
from . import edition
HERE=Path(__file__).parent

def jobs():
    prior=campaign.read(OLD/'RETAINED.json')['cases']
    survey=OLD.parent/'death_survey'
    extra=[dict(label='discard-'+str(r['index']),job=campaign.read(survey/'cases'/f"{r['index']}.json")['job']) for r in campaign.read(survey/'ROUTES.json')['cases']]
    return prior+extra

def one(r):
    label=r['label']; target=HERE/f'OUT-{label}.json'
    if target.exists():return campaign.read(target)
    old=OLD.parent/'v79'/f'REPLAY_{label}.json'
    if old.exists():before=campaign.read(old)['after']
    else:
        try:
            _,line=runner.worker(r['job'],original.__name__,2000);before=score(json.loads(line))
        except TypeError as exc:
            if str(exc)!='cannot unpack non-iterable NoneType object':raise
            before=dict(exception=str(exc))
    if 'exception' in before:
        _,line=runner.worker(r['job'],edition.__name__,2000);new=json.loads(line);fixed=score(new)
        result=dict(label=label,job=r['job'],previous=before,corrected=fixed,inputs=new['actions'],version=edition.interface_signature().state_sha256)
        campaign.write(target,result)
    else:
        result=dict(label=label,job=r['job'],previous=before)
        campaign.write(target,result)
    print(label,before.get('exception',before.get('reason')),flush=True);return result
if __name__=='__main__':
    import sys
    cases=jobs()
    for r in cases:
        if not sys.argv[1:] or r['label'] in sys.argv[1:]:one(r)
