"""Check each mixed-room death timer against its pre-wait monster and both signed frames."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_round22_fungus import receipts as previous

OP='wait_for_spores_after_lethal_strike'
landing=previous.landing
def note(b,a,n,i,geometry):
    r=previous.note(b,a,n,i,geometry)
    if r and r.get('operation')==previous.OP and r['powers']==[[23,1],[37,2]]:
        return dict(r,operation=OP)
    return r
build=bind(landing.build,note=note)

def verify_extra(row,shape,parent_verify):
    notes=row.get('extended_actions') or []
    if not any(r.get('operation')==OP for r in notes):return previous.verify_extra(row,shape,parent_verify)
    assert (shape.width,shape.actions)==(3657,224) and row['model_interface']==dict(version=shape.version,actions=224,observation=3657)
    assert [(r['index'],r['action']) for r in notes]==[(i,a) for i,a in enumerate(row['actions']) if a>=193]
    for r in notes:
        if r.get('operation')!=OP:
            previous.verify_extra(dict(model_interface=row['model_interface'],actions=[r['action']],extended_actions=[dict(r,index=0)]),shape,parent_verify)
        else:
            assert r['action']==223 and r['slot']==0 and r['species']==previous.clock.FUNGI and r['maximum']>0 and r['powers']==[[23,1],[37,2]]
            assert landing.SHA.fullmatch(r['source']) and landing.SHA.fullmatch(r['after']) and r['source']!=r['after']
