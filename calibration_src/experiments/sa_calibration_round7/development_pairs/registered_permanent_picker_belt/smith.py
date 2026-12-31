"""Certify original campfire discard, cancel and preview controls for the observed combat-only potions."""
from dataclasses import replace
from experiments.wing_removal_640.session import current_deck
from ...grids.session import POTION,positions
from ..campfire_inventory.session import GAPS

COMBAT_ONLY={POTION[name]+1 for name in ('GAMBLERS_BREW','SNECKO_OIL','SWIFT_POTION','ATTACK_POTION','ENERGY_POTION')}
def install(e):
    if getattr(e,'_full_smith_belt_installed',False):return e
    e._full_smith_belt_installed=True
    prior=e._r7_grid_list
    def publish(p):
        f=prior(p);raw=p.raw
        if (f is not e._current or f.page not in ('PERMANENT_CARD_GRID','PERMANENT_CARD_PREVIEW') or len(f.action_gaps)!=1 or f.action_gaps[0] not in GAPS or
              p is not e._r7_picker or p.label!='REST' or p.task!=3 or p.mapped is not None or raw is not e._raw or raw is not e._source._current or
              f.engine_steps!=raw.engine_steps or raw.engine_steps!=e._source._env.steps or p.cards!=current_deck(e) or p.raw.packet_sha256!=raw.choice_metadata['packet_sha256']):return f
        wires=f.state.vector[17:22];slots={i for i,k in enumerate(wires) if k}
        if not slots or raw.raw_base[17:22]!=wires or not set(wires)-{0}<=COMBAT_ONLY or p.selectable!=tuple(range(len(p.positions))):return f
        if any(not raw.backend_mask[75+j] or not any((b.policy_id,b.simulator_id)==(105+j,75+j) for b in raw.bindings) for j in slots):return f
        if tuple(f.state.vector[2684:2684+len(p.positions)])!=tuple(203+i for i in p.positions) or positions(e,p.base,raw,p.cards,3)!=p.positions:return f
        expected={105+j for j in slots}|{173}|(set(range(110,110+len(p.positions))) if p.selected is None else {172})
        if expected!={i for i,on in enumerate(f.supported_actions) if on}:return f
        e._current=replace(f,policy_mask=f.supported_actions,action_gaps=());return e._current
    e._r7_grid_list=publish
    return e
