"""Public entry: keep the signed 3439-field parent's geometry and add Cauldron only at the end."""
from .....late_shops.courier.training import geometry
from .. import candidate

def wrap(parent, parent_signature=None):
    old=parent.interface_signature()
    if parent_signature is not None and old.metadata()!=parent_signature.metadata():
        raise ValueError('The declared parent does not match the runtime module')
    shape=geometry.describe(old)
    if (shape.width,shape.actions,shape.seven,shape.extra_at,geometry.smoke_offset(shape),geometry.tail(old.action_version))!=(3439,224,True,3323,3429,9):
        raise ValueError('Incompatible parent: expected the physical seven-actor, smoke and process fields')
    runtime=candidate.wrap(parent)
    runtime.map_return_parent=parent
    return runtime
