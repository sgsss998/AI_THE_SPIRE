"""Preserve textual assertions from older signed rule modules as explicit semantic failures."""
from types import SimpleNamespace
from unittest.mock import patch
import json


def structured(items):
    if not isinstance(items,(list,tuple)):
        raise TypeError('Expected a list of simulation check results')
    out=[]
    for x in items:
        if isinstance(x,str) and x:
            out.append(dict(kind='legacy_semantic_finding',message=x))
        elif isinstance(x,dict) and isinstance(x.get('kind'),str):
            out.append(x)
        else:
            raise TypeError(f'Unsupported rule finding: {x!r}')
    return out


def worker(suite,job,name,cap):
    # One episode runs in each worker process. The frozen layers retain their original checks.
    original=suite.edition.checks
    checks=SimpleNamespace(audit_frame=lambda f: structured(original.audit_frame(f)),
                           audit_transition=lambda b,a,n: structured(original.audit_transition(b,a,n)))
    with patch.object(suite.edition,'checks',checks):
        index,raw=suite.campaign.worker(job,name,cap)
    row=json.loads(raw)
    if row.get('semantic_counts',{}).get('legacy_semantic_finding'):
        row['legacy_finding_format']='retained_as_semantic_failure_v1'
    return index,json.dumps(row,separators=(',',':'))
