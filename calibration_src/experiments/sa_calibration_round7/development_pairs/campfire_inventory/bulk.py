"""Replay the previously registered campfires individually and retain all native receipts."""
from .original import HERE,CASES,run
from ... import campaign

def replay(task):
    index,command=task
    path=HERE/f'RETAIL_{index}_{command}.json'
    try:
        if path.exists():
            receipt=campaign.read(path)
            assert receipt['status']=='settled' and receipt['case']==campaign.sha(CASES/'cases'/f'{index}.json')
            assert receipt['fixture_sources']['RestPosition.java']==campaign.sha(HERE/'RestPosition.java')
        else:
            run(index,command)
        return dict(index=index,command=command,sha256=campaign.sha(path))
    except Exception as exc:
        return dict(index=index,command=command,error=repr(exc))

def main():
    ids=sorted(r['index'] for path in (CASES/'cases').glob('*.json') for r in [campaign.read(path)] if '/REST/REST_ROOM/' in r['previous_scene'])
    work=[(886,'fruit'),*((i,'discard') for i in ids)]
    assert len(ids)==29
    rows=[]
    for task in work:
        row=replay(task)
        rows.append(row)
        campaign.write(HERE/'RETAIL_COHORT.json',dict(registered=ids,receipts=rows))
        print(row,flush=True)
    assert all('error' not in r for r in rows),[r for r in rows if 'error' in r]
if __name__=='__main__':main()
