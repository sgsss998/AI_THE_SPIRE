"""Validate the action shared by an observable Fungi death animation and the existing timing mechanisms."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_permanent_picker_belt import receipts as parent
from ..registered_hand_bottle_rules.bark import receipts as landing
from . import spores
OP='wait_fungi_death_animation'

def note(b,a,n,i,geometry):
    clock=getattr(b,'spore_clock',None)
    if a!=223 or not clock or clock.settled:return parent.note(b,a,n,i,geometry)
    if not spores.delta(b,n):raise ValueError('Invalid original Fungi wait')
    return dict(index=i,action=a,operation=OP,slot=clock.slot,floor=clock.floor,maximum=int(clock.head[2]),
                powers=[[j+10,int(v)] for j,v in enumerate(clock.powers) if v],source=landing.fingerprint(b).hex(),after=landing.fingerprint(n).hex())
build=bind(landing.build,note=note)

def verify_extra(row,shape,parent_verify):
    receipts=row.get('extended_actions') or []
    if not any(r.get('operation')==OP for r in receipts):return parent.verify_extra(row,shape,parent_verify)
    assert (shape.width,shape.actions)==(3657,224) and row['model_interface']==dict(version=shape.version,actions=shape.actions,observation=shape.width)
    assert [(r['index'],r['action']) for r in receipts]==[(i,a) for i,a in enumerate(row['actions']) if a>=193]
    for r in receipts:
        if r.get('operation')!=OP:
            parent.verify_extra(dict(model_interface=row['model_interface'],actions=[r['action']],extended_actions=[dict(r,index=0)]),shape,parent_verify)
            continue
        assert r['action']==223 and r['slot'] in (0,1) and type(r['floor']) is int and type(r['maximum']) is int and r['maximum']>0
        assert r['powers']==[[23,1],[37,2]] and landing.SHA.fullmatch(r['source']) and landing.SHA.fullmatch(r['after']) and r['source']!=r['after']
