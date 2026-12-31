from . import cohort,edition
from ..following_combat.capture import replay
from ...wall.verify import legal
def run():
    rows=[]
    for c in cohort.campaign.read(cohort.HERE/'GROUPS.json')['groups']['corpse_explosion']:
        i=c['index'];r=cohort.campaign.read(cohort.HERE/'cases'/f'{i}.json');e,s,f=replay(edition,r['job'],r['prefix'])
        row=dict(index=i,seed=r['seed'],legal=legal(f),gaps=f.action_gaps)
        rows.append(row);print(i,len(row['legal']),row['gaps'],flush=True)
    cohort.campaign.write(cohort.HERE/'CHECK.json',rows)
if __name__=='__main__':run()
