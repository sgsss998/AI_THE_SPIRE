"""Register the three additive reward rules on the current endgame-capable environment."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session
from ...opening_inventory import version
from ..casualty_and_endgame import core_entry as parent
from ..forge_with_ornithopter import core_entry as forge
from ..joint_reward_stops import chest_candidate as chest
from ..mushroom_statue_loot import core_entry as mushroom

TAG='+joint-last-chest-forge-mushroom-v1'
SOURCES=tuple('development_pairs/chest_forge_mushroom/'+n for n in ('core_entry.py','panache_entry.py'))
RULE_TAGS=(chest.TAG,forge.TAG,mushroom.TAG)

def wrap(base):
    combined=mushroom.wrap(forge.wrap(chest.wrap(base)))

    def validate(frame,strip):
        name=frame.state.state_version
        if any(name.count(tag)!=1 for tag in RULE_TAGS) or name.count(TAG)!=int(strip):
            raise ValueError('Missing or duplicated joined reward rule')
        if tuple(sorted(RULE_TAGS,key=name.index))!=RULE_TAGS:
            raise ValueError('Joined reward rules are in the wrong order')
        name=name.replace(TAG,'') if strip else name+TAG
        return replace(frame,state=replace(frame.state,state_version=name))
    class Public(Session):
        def project(self,frame):return validate(frame,False)
    def make_session(engine=None):
        e=combined.make_engine() if engine is None else engine
        return Public(combined.make_session(e),e)
    @lru_cache
    def signature():
        return version(combined.interface_signature(),make_session,TAG,SOURCES)
    def frame(f):return combined.checks.audit_frame(validate(f,True))
    def transition(b,a,f):return combined.checks.audit_transition(validate(b,True),a,validate(f,True))
    return SimpleNamespace(__name__=__name__,__file__=__file__,make_engine=combined.make_engine,
                           make_session=make_session,interface_signature=signature,
                           checks=SimpleNamespace(audit_frame=frame,audit_transition=transition))

combined=wrap(parent)
make_engine=combined.make_engine
make_session=combined.make_session
interface_signature=combined.interface_signature
checks=combined.checks
