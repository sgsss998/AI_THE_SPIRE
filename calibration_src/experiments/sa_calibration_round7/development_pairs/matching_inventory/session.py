"""Expose the physical matching board for parties with reviewed card-acquisition behavior."""
from functools import lru_cache
from numbers import Integral
from pathlib import Path
import json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema
from ...match_board.observation import faces
from ...match_inventory import session as matching
from ...shop_range.audit import POT

board=matching.board
rules=json.loads(Path(__file__).with_name('BEHAVIOR.json').read_bytes())
ALLOWED=frozenset(matching.relic_id(n) for n in rules['observed_relics'])
COMBAT_ONLY=frozenset(rules['observed_belt'])
EGGS={matching.relic_id(k):v for k,v in rules['upgrade_kinds'].items()}

def supported(v):
    held={r for r in v[32:32+2*int(v[23]):2]}
    return bool(held) and held<=ALLOWED and all(POT.get(i) in COMBAT_ONLY for i in v[17:22] if i)

def preview(v,tiles):
    held=set(v[32:32+2*int(v[23]):2])
    upgrade_types={kind for rid,kind in EGGS.items() if rid in held}
    kinds=schema()['native_card_types']
    if len(tiles)!=24:return False
    for card,up in zip(tiles[::2],tiles[1::2],strict=True):
        kind=kinds.get(str(card-1))
        if not kind or up!=int(kind in upgrade_types):return False
    return True

def receipt(tiles,before,after,chosen,prior,post,last):
    picked=tuple(tiles[2*chosen:2*chosen+2])
    if not picked[0]:raise InterfaceMismatch('Cannot flip a removed tile')
    wins=before.first is not None and picked[0]==tiles[2*before.first]
    if wins and picked[1]!=tiles[2*before.first+1]:
        raise InterfaceMismatch('Identical faces disagree on the physical upgrade')
    old=board.deck(prior);new=board.deck(post)
    if new!=old+((picked,) if wins else ()):
        raise InterfaceMismatch('Physical match, selected upgrade and obtained deck disagree')
    # The original checker also audits HP, gold, relic counters, keys, potions,
    # every other face and the exact remaining board. It expects an unupgraded appended card.
    prior_style=post
    if wins and picked[1]:
        slot=706+2*len(old)+1
        if post[slot]!=picked[1]:raise InterfaceMismatch('Incorrect new physical deck row')
        prior_style=post[:slot]+(0,)+post[slot+1:]
    return board.result_of_flip(before,after,chosen,prior,prior_style,last)

def install(engine):
    if getattr(engine,'_r7_behavior_match',False):return engine
    engine._r7_behavior_match=True
    old_start=engine._start_match;old_step=engine.step
    bind(matching.install,RELICS=ALLOWED)(engine)
    expanded=engine._start_match
    def start(before,frame):
        v=frame.state.vector
        if frame.page!='DELEGATED' or v[5:10]!=(20,1,0,3,board.EVENT) or not supported(v):return old_start(before,frame)
        if not preview(v,faces(engine,frame)):return old_start(before,frame)
        result=expanded(before,frame)
        game=getattr(engine,'_match_game',None)
        if game is not None and result.page==board.INTRO:game.checked_inventory=True
        return result
    def step(a,*,frame_id,action_version):
        game=getattr(engine,'_match_game',None)
        if (game is None or not getattr(game,'checked_inventory',False) or game.phase!=board.PLAY
                or not isinstance(a,Integral) or not 110<=a<122):
            return old_step(a,frame_id=frame_id,action_version=action_version)
        tiles=faces(engine,engine._current)
        def check(before,after,chosen,prior,post,last):return receipt(tiles,before,after,chosen,prior,post,last)
        flip=bind(board.MatchMixin.step,result_of_flip=check)
        return flip(engine,a,frame_id=frame_id,action_version=action_version)
    engine._start_match=start;engine.step=step
    return engine
