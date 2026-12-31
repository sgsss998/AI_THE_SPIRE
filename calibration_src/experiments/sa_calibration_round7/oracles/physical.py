"""Audit S3152 while keeping all previous checks on their versioned prefix."""
from dataclasses import replace
from math import isfinite

from experiments.match_play193.board import MAX_CARD_WIRE
from . import extended
from .step_checks import mismatch
from ..deep_state.facing import SHIELD, SPEAR


def older(frame):
    return replace(frame,state=replace(frame.state,vector=frame.state.vector[:3127]))


def audit_frame(frame):
    values = frame.state.vector
    if len(values) != 3152:
        return [mismatch("state_width",3152,len(values))]
    issues = extended.audit_frame(older(frame))
    facing = values[3151]
    if facing not in (0,1,2) or (facing and (not values[7] or values[4]!=4 or (values[993],values[1045])!=(SHIELD,SPEAR))):
        issues.append(mismatch("invalid_shield_spear_facing","0 outside pincer, otherwise 1 or 2",facing))
    for i in range(12):
        card,up = values[3127+i*2:3129+i*2]
        if (not isfinite(card) or int(card)!=card or not 0 <= card <= MAX_CARD_WIRE
                or up not in (0,1) or (not card and up)):
            issues.append(mismatch(f"invalid_board_card_{i}","card identity and upgrade flag",[card,up]))
        visible = 322+i*6
        if (frame.page=="MATCH_BOARD" and values[visible]==13 and values[visible+2]
                and values[visible+1] and int(values[visible+1])!=card):
            issues.append(mismatch(f"hidden_vs_revealed_card_{i}",values[visible+1],card))
    return issues


def audit_transition(before,action,after):
    if len(before.state.vector)!=3152 or len(after.state.vector)!=3152:
        return []
    return extended.audit_transition(older(before),action,older(after))
