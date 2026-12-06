"""Bind policy action 223 to the exact observed single death and its complete status row."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_slime_and_purge_effects import receipts as previous
from . import clock

landing=previous.landing
OP='wait_for_spores_after_glass_knife'
def note(b,a,n,i,geometry):
    mark=getattr(b,'fungus_clock',None)
    if a!=223 or not mark or mark.settled:return previous.note(b,a,n,i,geometry)
    start=mark.offset()+10
    x,y=b.state.vector,n.state.vector
    assert b.engine_steps==n.engine_steps and b.frame_id!=n.frame_id and n.fungus_clock.settled
    assert x[:start]==y[:start] and x[start+42:]==y[start+42:] and y[start:start+42]==(0,)*42
    assert x[start:start+42]==mark.powers and not n.supported_actions[223]
    return dict(index=i,action=a,operation=OP,floor=int(x[3]),slot=mark.slot,maximum=int(mark.head[2]),
                species=int(mark.head[0]),powers=[[j+10,int(v)] for j,v in enumerate(mark.powers) if v],
                source=landing.fingerprint(b).hex(),after=landing.fingerprint(n).hex())

build=bind(landing.build,note=note)
def verify_extra(row,geometry,parent_verify):
    receipts=row.get('extended_actions') or []
    if not any(r.get('operation')==OP for r in receipts):return previous.verify_extra(row,geometry,parent_verify)
    assert (geometry.width,geometry.actions)==(3657,224) and row['model_interface']==dict(version=geometry.version,actions=224,observation=3657)
    assert [(r['index'],r['action']) for r in receipts]==[(i,a) for i,a in enumerate(row['actions']) if a>=193]
    for r in receipts:
        if r.get('operation')!=OP:
            previous.verify_extra(dict(model_interface=row['model_interface'],actions=[r['action']],extended_actions=[dict(r,index=0)]),geometry,parent_verify)
            continue
        assert r['action']==223 and r['slot']==0 and r['species']==clock.FUNGI and r['maximum']>0
        assert [a for a,n in r['powers']]==[21,37] and r['powers'][0][1]>0 and r['powers'][1][1]==2
        assert landing.SHA.fullmatch(r['source']) and landing.SHA.fullmatch(r['after']) and r['after']!=r['source']
