from . import survey,edition
from ..following_combat.capture import replay,step
from ...wall.verify import legal
def run():
    rows=[]
    for row in survey.campaign.read(survey.HERE/'ROUTES.json')['cases']:
        if row['reason']=='loss' or row['index'] in (2949,4704):continue
        job=survey.campaign.read(survey.HERE/'cases'/f"{row['index']}.json")['job']
        e,s,f=replay(edition,job,row['inputs'][:-1]);prior=survey.state(e,f);a=row['inputs'][-1];f=step(s,f,a)
        after=survey.state(e,f)
        rows.append(dict(index=row['index'],floor=row['floor'],action=a,step=len(row['inputs']),cause=row['cause'],
                         page=f.page,selection=dict(e._raw.choice_metadata['selection']),before=prior,after=after))
        print(row['index'],a,row['cause'],f.page,e._raw.choice_metadata['selection']['task_name'],[(m['id'],m['hp'])for m in after['rows']['rows']],flush=True)
    survey.campaign.write(survey.HERE/'NEXT.json',rows)
if __name__=='__main__':run()
