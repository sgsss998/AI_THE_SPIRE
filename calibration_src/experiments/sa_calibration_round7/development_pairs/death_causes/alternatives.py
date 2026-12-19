from . import cohort,edition
from ..following_combat.capture import replay,step
from ... import campaign
def run():
    archive=campaign.read(cohort.HERE/'verified/BRANCHES.json');known=[]
    for row in archive['cases']:
        missed=[r for r in row['branches'] if r['next_gaps']]
        if not missed:continue
        case=campaign.read(cohort.HERE/'cases'/f"{row['index']}.json")
        for b in missed:
            e,s,f=replay(edition,case['job'],case['prefix']);prior=cohort.survey.state(e,f)
            out=step(s,f,b['action']);new=cohort.survey.state(e,out);sel=e._raw.choice_metadata['selection']
            known.append(dict(index=row['index'],seed=row['seed'],action=b['action'],physical=b['physical'],gaps=out.action_gaps,task=dict(sel),before=prior,after=new))
            print(row['index'],b['action'],sel.get('task_name'),[(r['id'],r['hp']) for r in new['rows']['rows']],flush=True)
    campaign.write(cohort.HERE/'verified/ALTERNATIVES.json',known)
if __name__=='__main__':run()
