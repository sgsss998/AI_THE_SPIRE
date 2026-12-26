"""Bind elapsed time to the original pending potion objects or fading slime corpse."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_battle_offer_belt import receipts as parent
from ..registered_split_slime_terminal import roster
from ...ordinary_pairs.brew.session import START,GRANT,KNOWN_WIRES
SLIME='wait_medium_slime_corpse'
BREW='wait_merchant_entropic_brew'
landing=parent.landing

def note(b,a,n,i,geometry):
    if a!=223:return parent.note(b,a,n,i,geometry)
    x,y=b.state.vector,n.state.vector
    c=getattr(b,'corpse',None)
    if isinstance(c,roster.Corpse) and not b.faded and c.matches(b.slime_parent):
        pos=roster.OFFSETS[2]+10
        assert n.corpse==c and n.faded and x[:pos]==y[:pos] and x[pos+42:]==y[pos+42:] and y[pos:pos+42]==(0,)*42
        details=dict(operation=SLIME,monster=int(c.head[0]),maximum=int(c.head[2]),slot=2,powers=[[j+10,int(k)] for j,k in enumerate(c.powers) if k])
    elif getattr(b,'arrivals',()):
        ids=tuple(int(k) for k in b.arrivals);assert x[17:19]==(0,0) and y[17:19]==ids and x[START:START+2]==tuple(k+GRANT for k in ids)
        assert y[START:START+2]==(0,0) and x[:17]==y[:17] and x[19:START]==y[19:START] and x[START+2:]==y[START+2:] and n.page==b.page
        details=dict(operation=BREW,ordered=ids,page=b.page)
    else:return parent.note(b,a,n,i,geometry)
    assert b.engine_steps==n.engine_steps and b.frame_id!=n.frame_id and not n.supported_actions[223]
    return dict(index=i,action=a,floor=int(x[3]),source=landing.fingerprint(b).hex(),after=landing.fingerprint(n).hex(),**details)

build=bind(landing.build,note=note)
def verify_extra(row,shape,parent_verify):
    receipts=row.get('extended_actions') or []
    if not any(z.get('operation') in (BREW,SLIME) for z in receipts):return parent.verify_extra(row,shape,parent_verify)
    assert (shape.width,shape.actions)==(3657,224) and row['model_interface']==dict(version=shape.version,actions=224,observation=3657)
    assert [(z['index'],z['action']) for z in receipts]==[(i,a) for i,a in enumerate(row['actions']) if a>=193]
    for z in receipts:
        op=z.get('operation')
        if op not in (BREW,SLIME):
            parent.verify_extra(dict(model_interface=row['model_interface'],actions=[z['action']],extended_actions=[dict(z,index=0)]),shape,parent_verify)
            continue
        assert z['action']==223 and type(z['floor']) is int and landing.SHA.fullmatch(z['source']) and landing.SHA.fullmatch(z['after']) and z['source']!=z['after']
        if op==BREW:assert z['page'] in ('SHOP_GRID','SHOP_GRID_CONFIRM') and len(z['ordered'])==2 and all(k in KNOWN_WIRES for k in z['ordered'])
        else:assert z['slot']==2 and z['monster']==roster.SPIKE and z['maximum']>0 and [r[0] for r in z['powers']]==[18,23] and all(r[1]>0 for r in z['powers'])
