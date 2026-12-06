"""Sign an explicit original exhausted-card reset on the shared, contextual wait input."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_hand_bottle_rules.bark import receipts as prior
from . import exhaust

OP='wait_exhaust_cost_reset'
def note(before,action,after,index,geometry):
    ident=exhaust.read(before.state.vector)
    if action!=exhaust.WAIT or ident is None:
        return prior.note(before,action,after,index,geometry)
    shape=geometry.current()
    if (before.action_version!=shape.version or before.page!=after.page or before.engine_steps!=after.engine_steps
            or before.frame_id==after.frame_id or exhaust.read(after.state.vector) is not None
            or exhaust.trim(before).state.vector!=exhaust.trim(after).state.vector):
        raise ValueError('Exhausted occurrence did not finish its own visual reset')
    return dict(index=index,action=action,source=prior.fingerprint(before).hex(),after=prior.fingerprint(after).hex(),
                operation=OP,instance=ident,card=exhaust.NIGHTMARE,before_cost=0,after_cost=3)

build=bind(prior.build,note=note)

def verify_extra(row,shape,parent_verify):
    receipts=row.get('extended_actions') or []
    if not any(r.get('operation')==OP for r in receipts):return prior.verify_extra(row,shape,parent_verify)
    prior.require((shape.width,shape.actions)==(3657,224) and row.get('model_interface')==dict(version=shape.version,actions=shape.actions,observation=shape.width),'Different exhaust timing contract')
    prior.require([(r['index'],r['action']) for r in receipts]==[(i,a) for i,a in enumerate(row['actions']) if a>=193],'Missing or duplicated animation input')
    for r in receipts:
        if r.get('operation')!=OP:
            prior.verify_extra(dict(model_interface=row['model_interface'],actions=[r['action']],extended_actions=[dict(r,index=0)]),shape,parent_verify)
            continue
        prior.require(r['action']==exhaust.WAIT and prior.SHA.fullmatch(r['source']) and prior.SHA.fullmatch(r['after']) and r['source']!=r['after'],'Exhausted card did not advance')
        prior.require(type(r.get('instance')) is int and 0<=r['instance']<=32767 and (r.get('card'),r.get('before_cost'),r.get('after_cost'))==(exhaust.NIGHTMARE,0,3),'Wrong exhausted occurrence or cost')
