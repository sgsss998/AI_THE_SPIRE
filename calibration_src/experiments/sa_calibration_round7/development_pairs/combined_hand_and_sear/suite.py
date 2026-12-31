"""Replay all nine development originals to their observed endpoint, keeping explicit open original-state findings."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from ..hexaghost_burn import full_games as baseline
from ..card_instances_fresh.coverage import measured_original
from . import campaign,native_compare

def check(i,name):
    files=campaign.files;folder=baseline.source(i)
    previous=files.read(baseline.OUT/f'{i}.json')
    result=native_compare.adjudicate(folder,name,i in (8,9))
    assert result['naturally_replayed'] and result['checked_original_inputs']==result['original_inputs']==previous['checked']
    assert result['journal_sha256']==previous['journal']==files.sha(folder/'ACTIONS.jsonl')
    problems=result['unbound_or_different'];first=result['first_problem']
    assert result['passing_in_measured_scope']==(not problems)==previous['fully_matched']
    assert bool(problems)==(i==9)
    assert first==previous['first_problem'] and previous['retained_issues']==problems
    count=result['checked_original_inputs'] if not first else max(0,first['index']-1)
    actual=measured_original(folder,result['original_inputs'],count)
    return dict(**actual,game=i,signature=result['signature']['state_sha256'],checked=result['checked_original_inputs'],
            naturally_replayed=result['naturally_replayed'],groups=result['field_group_checks'],fully_matched=result['passing_in_measured_scope'],
            first_problem=first,retained_issues=problems,verified_auto_burns=len(result['bound_end_turn_burns']),
            cause_counts=dict(Counter(p['kind'] for p in problems)))

def run(indices,destination,name=campaign.DEFAULT):
    folder=destination.parent/'originals';folder.mkdir(exist_ok=True)
    data=[]
    for i in indices:
        result=check(i,name);data.append(result);campaign.files.write(folder/f'{i}.json',result)
        print(i,result['checked'],result['groups'],result['cause_counts'],flush=True)
    summary=dict(edition=name,signature=data[0]['signature'],natural=sum(z['naturally_replayed'] for z in data),
        fully_matched=sum(z['fully_matched'] for z in data),original_inputs=sum(z['checked'] for z in data),
        field_groups=sum(z['groups'] for z in data),games=data)
    campaign.files.write(destination,summary)
    return summary
if __name__=='__main__':
    a=ArgumentParser();a.add_argument('--games',nargs='+',type=int,default=list(range(1,10)));a.add_argument('--output',required=True,type=Path)
    v=a.parse_args()
    if v.output.exists() or any(i not in range(1,10) for i in v.games):a.error('Use a fresh destination and recorded original')
    run(v.games,v.output)
