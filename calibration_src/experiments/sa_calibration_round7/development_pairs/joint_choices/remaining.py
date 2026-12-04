"""Resume full games for the 503 annotated historical counterexamples on the joint edition."""
from collections import Counter
import json
from ..rescore import score
from ... import campaign,campfire_event_and_nightmare as edition
from ...deep_state.historical_routes.current.build_paths.panache.wide import campaign as runner
from .recheck import HERE

def run():
    old=HERE.parent/'v78/previously_flagged';out=HERE/'remaining'
    out.mkdir(exist_ok=True)
    source=campaign.read(old/'RESULT.json')
    assert campaign.sha(old/'manifest.json')==source['manifest_sha256']
    indices=source['remaining'];assert len(set(indices))==len(indices)==503
    signature=edition.interface_signature().state_sha256
    catalog=campaign.read(old/'manifest.json')
    jobs={job['index']:job for job in catalog['jobs']}
    registration=dict(source=campaign.sha(old/'RESULT.json'),source_manifest=source['manifest_sha256'],
        version=runner.environment(edition.__name__),jobs=[jobs[i] for i in indices])
    pin=out/'manifest.json'
    if pin.exists():assert registration==campaign.read(pin)
    else:campaign.write(pin,registration)
    clean=[];remaining=[];ends=Counter()
    for index in indices:
        source_file=old/f'{index}.json'
        prior=campaign.read(source_file);job=jobs[index]
        assert prior['job']==job and (prior['after']['flagged'] or prior['after']['reason'] not in campaign.TERMINAL)
        path=out/f'{index}.json'
        if not path.exists():
            ix,data=runner.worker(job,edition.__name__,2000);record=json.loads(data)
            assert ix==index and record['seed']==job['seed'] and record['determinism']['matched']
            campaign.write(path,dict(index=index,source=campaign.sha(source_file),signature=signature,job=job,after=score(record),audit=record['audited_process_sha256']))
        case=campaign.read(path)
        assert case['source']==campaign.sha(source_file) and case['signature']==signature and case['job']==job
        result=case['after'];ends[result['reason']]+=1
        if not result['flagged'] and result['reason'] in campaign.TERMINAL:clean.append(index)
        else:remaining.append(index)
        campaign.write(out/'SUMMARY.json',dict(signature=signature,registered=503,completed=len(clean)+len(remaining),
                      clean=clean,remaining=remaining,ends=ends))
    assert len(clean)+len(remaining)==503
if __name__=='__main__':run()
