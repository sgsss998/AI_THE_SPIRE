"""Resume full seven-game original comparisons on the integrated interface and independently replay the actions."""
from ... import campaign,campfire_event_and_nightmare as edition
from ...deep_state.historical_routes.current.build_paths.panache.wide.suite import check
from .recheck import HERE

def run():
    root=HERE/'random_originals';root.mkdir(exist_ok=True)
    sig=edition.interface_signature().state_sha256
    rows=[]
    for i in range(1,8):
        path=root/f'{i}.json'
        if not path.exists():
            row=check(edition.__name__,i,True)
            campaign.write(path,dict(signature=sig,case=row))
        case=campaign.read(path)
        assert case['signature']==sig and case['case']['game']==i
        rows.append(case['case'])
        campaign.write(HERE/'SEVEN_PROGRESS.json',dict(signature=sig,completed=len(rows),cases=rows))
        print(i,rows[-1]['inputs'],rows[-1]['reason'],flush=True)
    assert sum(r['inputs'] for r in rows)==1442 and sum(r['original_groups'] for r in rows)==26696
if __name__=='__main__':run()
