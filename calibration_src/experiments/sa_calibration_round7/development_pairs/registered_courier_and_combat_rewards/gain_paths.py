"""Check whether the newly clean games actually reached the preceding version's first anomaly."""
from . import run
from ..registered_reward_and_selection import cohort_audit as audit

def main():
    files=audit.records.files
    def read(directory):
        report=files.read(directory/'AUDIT_367.json')
        root=directory/'cohort'/report['signature']/report['runner']
        summary=root/'RESULT_0_of_1.json'
        assert files.sha(summary)==report['report_sha256']
        return report,root,{r['index']:r for r in files.read(summary)['rows']}
    now,folder,current=read(run.HERE)
    was,previous,old=read(run.prior.HERE)
    assert set(old)==set(current) and now['compared_to']==was['signature']
    rows=[]
    for i,item in current.items():
        if not old[i]['flags'] or item['flags']:
            continue
        records=[]
        for path,summary in ((previous,old[i]),(folder,item)):
            file=path/'routes'/f'{i:04d}.json.gz'
            assert files.sha(file)==summary['record']
            records.append(audit.records.load_route(file)['row'])
        a,b=records
        prefix=next((j for j,(x,y) in enumerate(zip(a['actions'],b['actions'])) if x!=y),
                    min(len(a['actions']),len(b['actions'])))
        first=audit.records.first(a)[0]
        rows.append(dict(index=i,previous_route=old[i]['record'],new_route=item['record'],previous_first=first,
                         shared_prefix=prefix,reached_previous_problem=prefix>=first,end=b['reason'],floor=b['engine_floor']))
    files.write(run.HERE/'GAIN_PATHS.json',dict(previous=was['signature'],current=now['signature'],
                gained=len(rows),reached=sum(r['reached_previous_problem'] for r in rows),rows=rows))
    print(len(rows),sum(r['reached_previous_problem'] for r in rows),flush=True)
if __name__=='__main__':main()
