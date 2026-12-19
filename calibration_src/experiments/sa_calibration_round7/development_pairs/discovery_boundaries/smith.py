"""Match the three bottled relic types with their physical permanent card during campfire upgrades."""
from dataclasses import replace
from numbers import Integral
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as local
from ...bonfire_colorless.smith import session as old
from ...late_shops.remaining_goods.session import BOTTLE, CARD_TYPES
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch


def references(frame, engine):
    values = frame.state.vector
    carried = {rid for rid in values[32:112:2] if rid in BOTTLE}
    deck = old.current_deck(engine)
    if not carried or len(deck) != values[22]:
        return frame
    if any(card[:2] != values[706+2*i:708+2*i] for i,card in enumerate(deck)):
        return frame
    expected = {BOTTLE[rid][0]: BOTTLE[rid][1] for rid in carried}
    bound = [(CARD_TYPES.get(str(card[0]-1)),i+1) for i,card in enumerate(deck) if card[3]]
    if len(bound)!=len(expected) or {kind for kind,_ in bound}!=set(expected):
        return frame
    refs = [2,0,0,0]
    for kind, index in bound:
        refs[expected[kind]+1]=index
    return replace(frame,state=replace(frame.state,vector=values[:3114]+tuple(refs)+values[3118:]))


positions = local(old.positions, flame_reference=references)
pick = local(old.SingleGridMixin.step, positions=positions)
drop = local(old.SingleGridMixin._r7_grid_discard, positions=positions)


def install(engine):
    old_step=engine.step
    active=None
    def advance(action, *, frame_id, action_version):
        nonlocal active
        with engine._lock:
            frame=engine._current
            if active is not None and engine._r7_picker is active:
                raw=active.raw if active.mapped is None else active.final_raw
                if not frame or frame.frame_id!=frame_id or raw is not engine._source._current or raw is not engine._raw:
                    raise StaleFrameError('Expired campfire selection')
                if frame.action_version!=action_version:
                    raise InterfaceMismatch('Unexpected campfire action version')
                if isinstance(action,bool) or not isinstance(action,Integral) or not 0<=action<len(frame.supported_actions) or not frame.supported_actions[action]:
                    raise UnverifiedSemanticsError('Unavailable campfire action')
                if action==173 and active.mapped is None and active.selected is None:
                    result=engine._return_inventory_fire(active)
                    active=None
                    return result
                if 105<=action<110:
                    if active.mapped is None:
                        shadow=engine._inventory_shadow
                        old.require(shadow.is_valid(75+action-105) and shadow.step(75+action-105),'Missing bottled item on saved campfire')
                    return drop(engine,active,action)
                result=pick(engine,action,frame_id=frame_id,action_version=action_version)
                if active.mapped is not None:
                    if references(active.mapped,engine).state.vector[3114:3118]!=active.bottle_refs:
                        raise InterfaceMismatch('Upgrading changed the bottled permanent card')
                    if engine._r7_picker is None:
                        active=None
                return result

            eligible=(frame is not None and engine._raw is engine._source._current and
                      old.clicked(frame,engine._raw,action) and
                      any(rid in old.BOTTLES[1:] for rid in frame.state.vector[32:112:2]))
            if eligible:
                deck=old.current_deck(engine);shadow=engine._source._env.clone()
            following=old_step(action,frame_id=frame_id,action_version=action_version)
            if not eligible or following.page!='GRID_UNVERIFIED':
                return following
            before,after=frame.state.vector,following.state.vector
            if before[:6]!=after[:6] or before[16:26]!=after[16:26] or before[32:322]!=after[32:322] or old.current_deck(engine)!=deck:
                return following
            slots=positions(engine,following,engine._raw,deck,3)
            if not slots:
                return following
            active=old.Picker(3,'REST',frame,following,engine._raw,deck,slots,tuple(range(len(slots))))
            active.bottle_refs=references(following,engine).state.vector[3114:3118]
            engine._r7_picker=active
            engine._inventory_fire,engine._inventory_shadow=frame,shadow
            return engine._r7_grid_list(active)
    engine.step=advance
    return engine
