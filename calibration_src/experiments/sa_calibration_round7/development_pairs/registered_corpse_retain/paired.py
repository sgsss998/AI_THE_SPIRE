"""Bind all original hand UUIDs and rights in both one-card and zero-card retain branches."""
from types import SimpleNamespace
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_casualty_continuity import paired as parent
from ..registered_retired_turns import later
from ..registered_slime_split_family.paired import schema
from . import original,candidate

def compare(e,f,row,mapping,initial):
    issues,actions=parent.comparator.compare(e,f,row,mapping,initial)
    block=next(b for b in schema()['base_blocks'] if b['name']=='class')
    i=block['offset']+next(j for j,x in enumerate(block['fields']) if x['name']=='retain_amount')
    raw=int(f.state.vector[i]);native=int(row['witness']['powers'].get('Retain Cards',0))
    if issues.get('powers'):
        one=dict(issues['powers']['sim']);two=issues['powers']['original']
        if raw:one['RETAINCARDS']=raw
        if one==two:issues.pop('powers')
        else:issues['powers']=dict(sim=one,original=two)
    if raw!=native:issues['retain_amount']=dict(sim=raw,original=native)
    return issues,actions

def run(variant):
    h=original.HERE;tiles=parent.original;db=tiles.parent.direct.survey.d
    folder=original.HERE if variant=='empty' else later.original.HERE/'retained'
    path=folder/'ORIGINAL_1826_present.json';d=db.read(path)
    steps=(*tiles.STEPS[1826],*later.TAIL[1826],*d['additional_choices'])
    out=h/'comparison'/variant;out.mkdir(exist_ok=True,parents=True)
    def indir(p):return path if p.name=='ORIGINAL_1826_present.json' else p
    io=SimpleNamespace(**dict(vars(db),read=lambda p:db.read(indir(p)),sha=lambda p:db.sha(indir(p))))
    survey=SimpleNamespace(**dict(vars(tiles.parent.direct.survey),d=io))
    direct=SimpleNamespace(**dict(vars(tiles.parent.direct),survey=survey))
    actual=SimpleNamespace(**dict(vars(tiles.parent),direct=direct))
    org=SimpleNamespace(**dict(vars(tiles),HERE=out,parent=actual,STEPS={1826:steps}))
    comparator=SimpleNamespace(**dict(vars(parent.comparator),compare=compare))
    return bind(parent.run,original=org,comparator=comparator,candidate=candidate)(1826)

if __name__=='__main__':
    import sys
    for choice in sys.argv[1:]:run(choice)
