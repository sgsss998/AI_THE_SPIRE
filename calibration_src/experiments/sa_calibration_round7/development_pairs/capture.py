"""Recover actual actions on a signed successor after an older trace changed its target numbering."""
from importlib import import_module
from argparse import ArgumentParser
from pathlib import Path
import json
from . import campaign as runner
from .. import campaign as files
from ..death_family.verify import to
from ..shop_range.audit import REL,POT
from ..wall.verify import legal
from ..deep_state.reptomancer_runner import geometry
from ..death_family.session import r3

def capture(directory,seed,dest):
    meta=files.read(directory/'manifest.json')
    name=meta['edition'];job=next(j for j in meta['jobs'] if j['seed']==seed)
    ed=import_module(name)
    saved=files.read(directory/(str(job['index'])+'.json'))['after']
    with geometry.using(geometry.signature(ed)):
        row=runner.trial(seed,job['strategy'],cap=meta['cap'],runtime=ed,verify_repeat=False)
    assert saved['repeat'] and saved['trace']==row['trace_sha256']
    gap=row['first_partial'];n=gap['step'] if gap else len(row['actions'])
    e,s,f=to(import_module(name),seed,row['actions'][:n]);v=f.state.vector
    assert gap is None or gap['after']['page']==f.page
    out=dict(seed=seed,edition=name,source=files.sha(directory/'manifest.json'),policy=row['strategy'],first=n,
        actions=row['actions'][:n],page=f.page,rights=legal(f),gaps=list(f.action_gaps),floor=v[3],
        relics=[(REL.get(i),k) for i,k in zip(v[32:112:2],v[33:112:2]) if i],belt=[POT.get(i) for i in v[17:22]],
        current_trace=row['trace_sha256'])
    raw=e._source._current
    if v[7]:
        witness=r3.ordinary.observer().inspect(e._source._env)
        out['combat']={k:witness[k] for k in ('rows','physical_order','steps','turn','input','card_queue','queue','turn_ended','end_queued')}
        out['selection']=dict(raw.choice_metadata.get('selection') or {})
        out['bindings']=[(b.policy_id,b.simulator_id,b.operation) for b in raw.bindings]
    files.write(dest,out);print(seed,n,f.page,out['relics'],out['belt'],flush=True)
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('seed',type=int);p.add_argument('dest',type=Path)
    args=p.parse_args();capture(args.directory,args.seed,args.dest)
