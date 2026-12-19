"""Capture the actual physical input behind later combat stops."""
from . import cohort,edition
from ..following_combat.capture import replay
from ... import campaign
def run():
    rows=[]
    for p in sorted((cohort.HERE/'verified/routes').glob('*.json')):
        r=campaign.read(p);a=r['after']
        if 'death_boundary_unknown' not in a['cause']:continue
        c=campaign.read(cohort.HERE/'cases'/f"{r['index']}.json")
        e,s,f=replay(edition,c['job'],r['inputs'])
        physical=cohort.survey.state(e,f)
        rows.append(dict(index=r['index'],seed=r['seed'],floor=a['floor'],actions=a['actions'],task=dict(e._raw.choice_metadata['selection']),physical=physical))
        print(r['index'],a['floor'],a['actions'],rows[-1]['task']['task_name'],[(m['id'],m['hp']) for m in physical['rows']['rows']],flush=True)
    campaign.write(cohort.HERE/'verified/ENDPOINTS.json',rows)
if __name__=='__main__':run()
