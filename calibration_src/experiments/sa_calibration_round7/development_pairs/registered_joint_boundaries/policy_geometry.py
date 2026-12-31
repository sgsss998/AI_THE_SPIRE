"""Record action 223 using its parent's field offset after checking the child's public version."""
from . import edition, geometry

for_runtime, using, describe = geometry.for_runtime, geometry.using, geometry.describe
signature, current, smoke_offset = geometry.signature, geometry.current, geometry.smoke_offset

def tail(version):
    if version != edition.interface_signature().action_version:
        raise ValueError('Unexpected policy action version for this geometry')
    return geometry.sentries.tail(edition.sentries.interface_signature().action_version)
