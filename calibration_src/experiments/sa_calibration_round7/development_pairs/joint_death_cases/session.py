"""Recognize a surviving large slime's one real attack and the player's three points of Thorns."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...dome import descendants as split
from ...ordinary_pairs import child_split
from ..gremlin_thieves.probe import FIELD

def lineage(a,b,boss,side):
    if side not in (0,1) or not boss or a[3:10]!=b[3:10] or a[4:9]!=(1,20,9,1,7):
        return None
    old=split.HOUSE.ROWS(a);new=split.HOUSE.ROWS(b)
    parent,sibling=old[2*side],old[2*(1-side)]
    other=2*(1-side);survivor=new[other]
    if (a[FIELD['status_thorns']]!=3 or a[FIELD['status_thorns']]!=b[FIELD['status_thorns']]
            or a[902]+1!=b[902] or parent[0]!=split.LARGE[side] or parent[4:8]!=(0,0,1,split.HOUSE.SPLIT_INTENT)
            or sibling[0]!=split.LARGE[1-side] or sibling[3:7]!=(0,0,0,1) or sibling[7]!=(1,3)[side]
            or sibling[8]<=0 or sibling[9]!=1 or survivor[:7]!=(sibling[0],sibling[1]-3,sibling[2],0,0,0,1)
            or survivor[1]<=0 or a[FIELD['hp']]-b[FIELD['hp']]!=max(0,sibling[8]-a[FIELD['block']])):
        return None
    weak=split.ordinary.STATUS['WEAK']
    if (any(row[k] for row in (parent,sibling,survivor) for k in range(10,52) if k!=weak)
            or survivor[weak]!=max(0,sibling[weak]-1)):
        return None
    # Validate all the original identity, birth-size and ghost coordinates with the
    # attacker's independently witnessed retaliation added back on a private copy.
    restored=list(b)
    restored[994+52*other]+=3
    return split.lineage(a,tuple(restored),None,side,boss)

# The existing publisher independently checks live actors, attack targets, both source
# packets, queue completion and vanishing parents. Its existing PhysicalRows maps once.
attach=_local_dependencies(child_split.attach,lineage=lineage)
