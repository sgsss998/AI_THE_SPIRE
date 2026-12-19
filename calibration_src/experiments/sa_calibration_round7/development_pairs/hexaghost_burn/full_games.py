"""Revalidate every completed original on the same Hexaghost-corrected S/A version."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from ... import campaign
from ...background_native.development_start import HERE as NATIVE
from ..combined_combat import native_compare
from ..hexaghost_terminal import edition
from ..card_instances_fresh.coverage import measured_original
from .compare import compose

HERE=Path(__file__).resolve().parent
OUT=HERE/'full_originals'

def source(index):
    directory=NATIVE/'development'/f'random{index:02d}'
    return directory/({8:'charm01',9:'seven01'}.get(index,'recording'))

def check(index):
    folder=source(index)
    sig=edition.interface_signature().state_sha256
    path=OUT/f'{index}.json'
    stamp=campaign.sha(folder/'ACTIONS.jsonl')
    if path.exists():
        old=campaign.read(path)
        if old['signature']!=sig or old['journal']!=stamp:raise ValueError('Mismatched signed evidence')
        return old
    report=compose(native_compare).adjudicate(folder,edition.__name__,index in (8,9))
    issue=report['first_problem']
    until=report['checked_original_inputs'] if not issue else max(0,min(report['checked_original_inputs'],issue['index']-1))
    measured=measured_original(folder,report['original_inputs'],until)
    assert measured['journal']==stamp
    out=dict(**measured,game=index,signature=sig,checked=report['checked_original_inputs'],groups=report['field_group_checks'],
             fully_matched=report['passing_in_measured_scope'],first_problem=issue,
             retained_issues=report['unbound_or_different'],verified_auto_burns=len(report['bound_end_turn_burns']))
    campaign.write(path,out)
    return out

def run(last):
    if not 1<=last<=9:raise ValueError('Unregistered original game')
    OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(2) as pool: data=list(pool.map(check,range(1,last+1)))
    keys=data[0]['situations']
    coverage={k:dict(original=sum(r['situations'][k]['original'] for r in data),
                     verified=sum(r['situations'][k]['paired'] for r in data)) for k in keys}
    result=dict(edition=edition.__name__,signature=edition.interface_signature().state_sha256,
                games=data,fully_matched=sum(r['fully_matched'] for r in data),reached_terminal=len(data),
                original_actions=sum(r['original'] for r in data),groups=sum(r['groups'] for r in data),
                maximum_floor=max(r['floor'] for r in data),situations=coverage)
    campaign.write(OUT/f'SUMMARY_{last}.json',result)
    print(last,result['fully_matched'],result['original_actions'],result['groups'],flush=True)
if __name__=='__main__':
    cli=ArgumentParser();cli.add_argument('count',type=int);run(cli.parse_args().count)
