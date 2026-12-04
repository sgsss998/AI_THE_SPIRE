"""Restore the actual special Apparition rarity without modifying previous shrine validators."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..bonfire_spirits import session as old
from experiments.common_relic193.rules import relic_id

TIERS={**old.shrine.TIERS,'Ghostly':'special'}
HELD={relic_id(n) for n in ('SACRED_BARK','MATRYOSHKA','SOZU')}
scope=SimpleNamespace(TIERS=TIERS,INTRO=old.shrine.INTRO,ACCEPT=old.shrine.ACCEPT,DOLL=old.shrine.DOLL,CIRCLET=old.shrine.CIRCLET)
physical_positions=bind(old.positions,shrine=scope)

def map_choice(f,raw,a):
    return (old.map_choice(f,raw,a) and f.state.vector[4]==2 and int(f.state.vector[16])==2
            and {k for k in f.state.vector[32:112:2] if k}==HELD)

def positions(e,f,raw,cards,task):
    names=e._source._backend.CARD_IDS
    if (f.state.vector[4]!=2 or int(f.state.vector[16])!=2 or any(f.state.vector[17:22])
            or {k for k in f.state.vector[32:112:2] if k}!=HELD or not any(names[c[0]-1]=='Ghostly' for c in cards)):
        return None
    return physical_positions(e,f,raw,cards,task)

grid_step=bind(old.grids.SingleGridMixin.step,positions=positions)
install_grid=bind(old.install,positions=positions,map_choice=map_choice,step_grid=grid_step)
commit=bind(old.shrine.ShrineRemovalMixin._r7_grid_commit,TIERS=TIERS)

def install(e):
    if getattr(e,'_ghostly_sacrifice',False):return e
    previous=e._r7_grid_commit
    def finish(p):
        if (p.label=='BONFIRE_SPIRITS' and p.task==8 and p is e._r7_picker and p.selected is not None
                and e._source._backend.CARD_IDS[p.cards[p.positions[p.selected]][0]-1]=='Ghostly'
                and positions(e,p.base,p.raw,p.cards,p.task)==p.positions):
            return commit(e,p)
        return previous(p)
    e._r7_grid_commit=finish
    install_grid(e);e._ghostly_sacrifice=True;return e

def project(f,e):return f
