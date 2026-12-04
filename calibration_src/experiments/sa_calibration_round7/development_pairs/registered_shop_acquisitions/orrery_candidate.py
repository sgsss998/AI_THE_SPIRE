"""Version Orrery's remembered card groups without changing policy input dimensions."""
from dataclasses import replace
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_rooms_and_boss_gifts import edition as previous
from ..registered_rewards_and_guardian.composition import compose
from . import orrery

FILES=tuple('development_pairs/registered_shop_acquisitions/'+n for n in (
    'orrery.py','orrery_candidate.py','gift_purchase.py','instant.py','gift_process.cpp','orrery_physical.cpp'))
build=bind(builder.wrap,session=orrery,TAG='+registered-orrery-card-map-memory-v1',FILES=FILES)

def checked(f):
    v=f.state.vector
    if v[6]!=5 or not f.supported_actions[176] or orrery.ITEM not in dict(orrery.instant.store.stock.relics(v)):
        return f,[]
    memory=v[orrery.MEMORY_OFFSET:706]
    if not any(memory):return f,[]
    rows=[tuple(memory[k:k+6]) for k in range(0,len(memory),6)]
    valid=rows[0]==(15,0,0,0,1,0)
    width=1 if orrery.instant.K('BUSTED_CROWN') in dict(orrery.instant.store.stock.relics(v)) else 3
    cards=[row for row in rows[1:] if any(row)]
    valid=valid and len(cards)%width==0 and len(cards)<=width*5 and rows[1:1+len(cards)]==cards
    valid=valid and all(row[0]==1 and row[1]>0 and row[2] in (0,1) and row[3:]==(i//width,1,0) for i,row in enumerate(cards))
    clean=replace(f,state=replace(f.state,vector=v[:orrery.MEMORY_OFFSET]+(0,)*len(memory)+v[706:]))
    return clean,[] if valid else [dict(kind='orrery_map_memory',actual=cards)]

def wrap(parent):
    child=build(parent);prior=child.checks
    def frame(f):
        base,issues=checked(f)
        return issues+prior.audit_frame(base)
    def transition(b,a,f):
        old,old_issues=checked(b);new,new_issues=checked(f)
        return old_issues+new_issues+prior.audit_transition(old,a,new)
    child.checks=SimpleNamespace(audit_frame=frame,audit_transition=transition)
    return child

# Keep the physical rule under the observers which verify the entire published state.
where=previous.rules.index(previous.previous.picker.wrap)
rules=previous.rules[:where]+(wrap,)+previous.rules[where:]
runtime,geometry,SilentA20=compose(previous.parent_geometry,rules)
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
