"""Use the actual pre-hit shuffle stream to predict the physical discard order and Horn draw."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ..selection_inventory import belt
from ..shop_range.followup.effects import Sequence
from ..event_results.shuffle import JAVA_MASK, MULT
from . import horn

SLICE=horn.family.schema()['enums']['CardId']['SLICE']+1

@lru_cache
def reader():
    source=Path(__file__).resolve().parents[1]/'deep_events/distilled/physical.cpp'
    with TemporaryDirectory() as tmp:return belt.build(tmp,source,'_r7_discovery_evidence')

def stream(env):
    return tuple(reader().read(env)[1])

def deck(items,words):
    rng=Sequence(words)
    state=(rng.next()^MULT)&JAVA_MASK
    order=list(items)
    for size in range(len(order),1,-1):
        while True:
            state=(state*MULT+11)&JAVA_MASK
            bits=state>>17
            index=bits%size
            if size&(size-1)==0:
                index=(size*bits)>>31
                break
            if bits-index+size-1<1<<31:break
        order[size-1],order[index]=order[index],order[size-1]
    return tuple(order),rng.state()

def gain(before,after,source,target,old,new,prior,final):
    if old[2] or not old[1] or source>=len(old[0]) or prior is None or final is None:return False
    v,w=before.state.vector,after.state.vector
    chosen=old[0][source]
    if chosen[0] not in horn.ATTACKS|{SLICE} or chosen[5] or chosen[4] not in (0,1):return False
    original,ending=deck(old[1]+(chosen,),prior)
    a,b=horn.ROWS(v),horn.ROWS(w)
    return (before.engine_steps+1==after.engine_steps and v[3:10]==w[3:10] and v[902]==w[902] and
            v[:3]==w[:3] and w[901]==v[901]-chosen[4]+1 and ending==final and
            a[target][0]==b[target][0] and a[target][2]==b[target][2] and
            a[target][1]>0 and a[target][6] and not b[target][1] and not b[target][6] and
            all(x==y for j,(x,y) in enumerate(zip(a,b)) if j!=target) and
            new[2]==original[:-1] and not new[1] and new[0]==old[0][:source]+old[0][source+1:]+original[-1:])
