"""Recover the registered first incomplete hand-belt decisions without modifying the original routes."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
import gzip,json
from pathlib import Path
from ..registered_unified_candidate import edition as parent, campaign as jobs
from ..registered_three_shapes import source as physical
from ..following_combat.capture import replay, step, legal
from ... import campaign
HERE=Path(__file__).resolve().parent
GAP='hand_belt_effect_or_target_unverified'
def cases():
    signature=parent.interface_signature().state_sha256
    result={}
    for p in (jobs.HERE/'first_boundaries'/signature).glob('*.json'):
        d=campaign.read(p)
        if GAP not in d['after']['gaps']:continue
        assert d['signature']==signature and d['job']['index']==d['index']
        result[d['index']]=d
    if len(result)!=34:raise ValueError('Expected all 34 registered first issues')
    return result
def route(c):
    matches=list((jobs.HERE/'cohort'/c['signature']).glob('*/routes/'+('%04d.json.gz'%c['index'])))
    path,=matches
    assert campaign.sha(path)==c['route']
    d=json.loads(gzip.decompress(path.read_bytes()))
    assert d['identity']['job']==c['job']
    return d['row']['actions']
def capture(c):
    idx=c['index'];file=HERE/f'CASE_{idx}.json'
    if file.exists() and campaign.read(file)['source_route']==c['route']:return
    acts=route(c);at=c['step'];e,s,f=replay(parent,c['job'],acts[:at-1]);a=acts[at-1]
    before=physical.snapshot(e,f);after=physical.snapshot(e,step(s,f,a))
    assert a==c['action'] and before['public']==c['before']['legal'] and after['public']==c['after']['legal']
    campaign.write(file,dict(index=idx,job=c['job'],source_route=c['route'],step=at,action=a,
                           before=before,after=after,menu=c['after'],prefix=acts[:at]))
if __name__=='__main__':
    cli=ArgumentParser();cli.add_argument('selection',nargs='*',type=int);a=cli.parse_args()
    c=cases()
    if a.selection:selection=[c[i] for i in a.selection]
    else:selection=list(c.values())
    with ProcessPoolExecutor(max_workers=2) as workers:list(workers.map(capture,selection))
