"""Publish counts only from the independently replayed public and retail records present on disk."""
from .survey import HERE,CASES,IDS,campaign
from . import edition
from collections import Counter

def run():
    groups=[];nrows=0;nframes=0;outcomes=Counter();clean=0
    sig=edition.interface_signature()
    totals=dict(living_wall=0,wing=0,purifier=0)
    for i in IDS:
        row=campaign.read(CASES/f'{i}.json')
        branch=campaign.read(HERE/'branches'/f'{i}.json')
        native=campaign.read(HERE/'paired'/f'{i}.json')
        route=campaign.read(HERE/'routes'/f'{i}.json')
        assert native['signature']==route['signature']==sig.state_sha256
        assert native['source']==campaign.sha(next(HERE.glob(f'RETAIL_{i}_*.json')))
        assert [(d['row'],d['master_index']) for d in native['physical_bindings']]==[(d['row'],d['source_index']) for d in branch['rows']]
        assert all(a['face']==b['face'][:2] for a,b in zip(native['physical_bindings'],branch['rows']))
        assert route['result']['repeat'] and route['identical_prefix']==route['original_steps']
        result=route['result'];outcomes[result['reason']]+=1;clean+=int(not result['flagged'])
        kind={'LIVING_WALL':'living_wall','WING_STATUE':'wing','PURIFIER':'purifier'}[row['original_problem']['before']['event']]
        totals[kind]+=1;nrows+=len(branch['rows']);nframes+=len(native['controls'])
        groups.append(dict(i=i,seed=row['job']['seed'],event=kind,physical=len(branch['rows']),original_frames=len(native['controls']),
                           previous=row['page'],original_inputs=route['original_steps'],restored_inputs=len(route['actions']),end=result['reason'],
                           floor=result['floor'],repeat=result['repeat'],first_later_issue=result['first_partial']))
    report=dict(signature=sig.state_sha256,shape=[sig.observation_dimension,sig.actions],source='17 previously flagged development seeds',
                cases=totals,physical_slots=nrows,original_frames=nframes,original_independent_draws=len(campaign.read(HERE/'ORIGINAL_RULES.json')['draws']),
                endpoints=outcomes,clean=clean,rows=groups)
    campaign.write(HERE/'RESULT.json',report)
    manifest={}
    for file in sorted(HERE.rglob('*')):
        if not file.is_file() or '__pycache__' in file.parts or file.suffix not in ('.json','.py','.md','.java') or file.name=='FILES.json':continue
        manifest[str(file.relative_to(HERE))]=campaign.sha(file)
    campaign.write(HERE/'FILES.json',manifest)
    print(report['cases'],nrows,nframes,outcomes,clean,sig.state_sha256,flush=True)
if __name__=='__main__':run()
