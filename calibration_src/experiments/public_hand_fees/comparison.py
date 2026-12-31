"""Version-aware per-row comparison for native replay tools."""
from .session import HAND,ROW,SUFFIX,displayed_cost,native_icon_cost,require


def hand_terms(point,frame,slot):
    """Native and model [visible cost or None, playable, needs target] on an ordinary hand."""
    require(frame.state.state_version.endswith(SUFFIX),"Expected a visible-cost model frame")
    require(point.payload['decision_boundary']['kind']=='COMBAT_WAIT',"Expected an ordinary hand")
    card=point.payload['hand'][slot]
    raw=point.game['combat_state']['hand'][slot]
    require(raw['uuid']==card['uuid'] and raw['id']==card['id'],"Unbound native hand occurrence")
    expected=native_icon_cost(card,point.capture_id,slot).displayed_cost
    b=HAND+ROW*slot
    return ([expected,int(raw['is_playable']),int(raw['has_target'])],
            [displayed_cost(frame.state,slot),int(frame.state.vector[b+3]),int(frame.state.vector[b+4])])
