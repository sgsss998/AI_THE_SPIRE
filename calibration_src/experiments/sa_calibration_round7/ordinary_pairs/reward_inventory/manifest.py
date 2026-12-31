"""Recreate separate receipts for the old-width menus, the wide map, and the fifth-game chest."""
from hashlib import sha256
from pathlib import Path
from . import context as c,candidate as narrow
from .map_return import candidate as maps
from .chest import adapter as chest,sample


def write(variant,base,files,path):
    ed=variant.wrap(base);sig=ed.interface_signature();up=base.interface_signature()
    initial=ed.make_session().reset(15)
    assert (len(initial.state.vector),len(initial.supported_actions))==(sig.observation_dimension,sig.actions)
    assert initial.state.state_version==sig.state_version and initial.action_version==sig.action_version
    runtime={n:sha256((c.campaign.HERE/n).read_bytes()).hexdigest() for n in sorted(set(files))}
    c.campaign.write(path,dict(parent=base.__name__,parent_state_sha256=up.state_sha256,state_sha256=sig.state_sha256,
                       actions_sha256=sig.action_source_sha256,state_dimension=sig.observation_dimension,action_dimension=sig.actions,
                       tracked_sources=runtime))


def run():
    write(narrow,c.base,narrow.SOURCES,c.HERE/'MODULE.json')
    write(maps,c.base,(*maps.SOURCES,*narrow.SOURCES),maps.session.HERE/'MODULE.json')
    write(chest,sample.base,chest.SOURCES,sample.HERE/'MODULE.json')
if __name__=='__main__':run()
