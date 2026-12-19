"""Validate a Horn trigger when two acid offspring straddle their retired parent."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_death_lifecycle import session as predecessor
from ..registered_death_lifecycle import horn as existing

def ordinary(w):
    if (w['physical_order']!=[0,-1,1] or len(w['rows'])!=2 or
        any(r['id']!='ACID_SLIME_M' or r['powers'] for r in w['rows']) or
        w['rows'][0]['max']!=w['rows'][1]['max']):
        return False
    # The causal comparison works in backing-engine slots only. The outer
    # split adapter already maps the survivor to the original third position.
    return existing.ordinary(dict(w,physical_order=[0,1]))

def install_engine(e):return e
def install(owner):
    from ..following_combat.session import decision_pages
    pages=decision_pages(owner)
    marker='_acid_split_horn_followup_installed'
    if getattr(pages,marker,False):return owner
    # Preserve the earlier general Horn rule. The second registration has
    # its own proof cache and accepts only this distinct physical layout.
    old=pages._death_lifecycle_horn
    condition=bind(existing.same_lifecycle,ordinary=ordinary)
    rules=SimpleNamespace(**dict(vars(existing),ordinary=ordinary,result=bind(existing.result,ordinary=ordinary),
            same_lifecycle=condition,continues=bind(existing.continues,same_lifecycle=condition)))
    try:
        pages._death_lifecycle_horn=False
        bind(predecessor.install,horn=rules)(owner)
    finally:
        pages._death_lifecycle_horn=old
    setattr(pages,marker,True)
    return owner
