import json
from ... import campaign
from ..v77 import campaign as runner
from ..rescore import score
from . import cohort,edition
def main():
    folder=cohort.HERE/'verified'/ 'routes';folder.mkdir(parents=True,exist_ok=True)
    signature=edition.interface_signature().state_sha256
    rows=[]
    for c in campaign.read(cohort.HERE/'GROUPS.json')['groups']['corpse_explosion']:
        i=c['index'];r=campaign.read(cohort.HERE/'cases'/f'{i}.json');path=folder/f'{i}.json'
        if path.exists() and campaign.read(path)['signature']==signature:rec=campaign.read(path)
        else:
            _,line=runner.worker(r['job'],edition.__name__,2000)
            raw=json.loads(line);summary=score(raw)
            assert summary['repeat']
            rec=dict(index=i,seed=r['seed'],old_inputs=r['steps'],old_floor=r['floor'],old_prefix_preserved=raw['actions'][:r['steps']]==r['prefix'],signature=signature,after=summary,inputs=raw['actions'])
            campaign.write(path,rec)
        rows.append(rec);print(i,rec['after']['reason'],rec['after']['floor'],rec['after']['actions'],flush=True)
    campaign.write(cohort.HERE/'verified'/ 'ROUTES.json',dict(signature=signature,cases=rows))
if __name__=='__main__':main()
