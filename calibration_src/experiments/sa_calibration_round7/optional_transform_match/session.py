"""Certify complete controls for proven transform grids and matched-event physical belts."""
from dataclasses import replace
from experiments.hand_selection_frontiers193 import session as transform
from experiments.match_play193 import session as board
from experiments.sa_calibration_round7.combat_edges.campaign_stops import match_potions as bottles
from silent_env.action193 import choice_action
from experiments.reward_mask_parity193.session import POTION_IDS


def certified_single(frame,engine):
    pick=getattr(engine,'_single',None)
    if pick is None or pick.settled is not None or pick.label not in transform.KNOWN_END:return False
    v=frame.state.vector
    if (engine._raw is not pick.raw or pick.raw is not engine._source._current or pick.raw.engine_steps!=frame.engine_steps
            or engine._source._env.steps!=frame.engine_steps or v[16:22]!=(2,0,0,0,0,0)
            or not (0<len(pick.rows)<=60) or pick.permitted_rows!=tuple(range(len(pick.rows)))
            or tuple(v[2684:2684+len(pick.rows)])!=tuple(203+pos for pos in pick.rows)
            or v[706:898]!=pick.base.state.vector[706:898]):return False
    public={i for i,on in enumerate(frame.supported_actions) if on}
    if frame.page=='SINGLE_TRANSFORM_GRID':
        return (pick.selected is None and v[26:29]==(1,1,0) and int(v[1769])==len(pick.rows)
                and public=={choice_action(i) for i in range(len(pick.rows))})
    if frame.page=='SINGLE_TRANSFORM_PREVIEW':
        selected=[i for i in range(len(pick.rows)) if v[325+6*i]]
        return selected==[pick.selected] and v[26:29]==(1,1,1) and v[1769]==0 and public=={172,173}
    return False


def certified_match(frame,engine):
    m=getattr(engine,'_match_game',None)
    if m is None or frame.page!=m.phase:return False
    v=frame.state.vector;raw=m.raw
    if (engine._raw is not raw or raw is not engine._source._current or raw.engine_steps!=frame.engine_steps
            or frame.engine_steps!=engine._source._env.steps or v[6:10]!=(1,0,3,board.EVENT) or v[16:22]!=raw.state.vector[16:22]
            or not 0<int(v[16])<=5 or any(v[17+int(v[16]):22]) or len(board.deck(v))!=int(v[22])):return False
    if m.phase==board.PLAY:
        shape=board.read_board(raw,m.attempts)
        if not 0<int(v[22])<96 or int(v[1769])!=len(shape.selectable):return False
        rights=set(shape.bindings())
    elif m.phase in (board.INTRO,board.RULES,board.COMPLETE):
        if v[1769]!=1 or v[322:328]!=(8,0,0,0,0,1):return False
        rights={board.CONTINUE}
    else:return False
    bag=[int(i) for i in v[17:17+int(v[16])]]
    if any(item and item not in POTION_IDS for item in bag):return False
    drop={105+i for i,item in enumerate(bag) if item}
    use={70+i for i,item in enumerate(bag) if item in bottles.DRINKS}
    if set(bottles.checked.drops(raw))!=drop:return False
    if use and (m.phase==board.COMPLETE or set(bottles.drinks(raw))!=use):return False
    return {a for a,on in enumerate(frame.supported_actions) if on}==rights|drop|use


def project(frame,engine):
    if frame.done or frame.policy_mask is not None:return frame
    if frame.action_gaps==(transform.GAP,):
        complete=certified_single(frame,engine)
    elif frame.action_gaps==('match_optional_inputs_unverified',):
        complete=certified_match(frame,engine)
    else:return frame
    return replace(frame,policy_mask=frame.supported_actions,action_gaps=()) if complete else frame
