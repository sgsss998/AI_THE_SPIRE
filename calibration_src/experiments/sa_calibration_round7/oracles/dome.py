"""Validate pending moves, including their owner and the living physical slot."""
from dataclasses import replace
from pathlib import Path
import json

from . import stasis
from ..dome.session import DOME

MOVES = json.loads((Path(__file__).resolve().parents[1]/"dome/schema.json").read_bytes())["moves"]


def prefix(frame):
    return replace(frame,state=replace(frame.state,vector=frame.state.vector[:3168]))


def audit_frame(frame):
    v = frame.state.vector
    if len(v)!=3173:
        return [stasis.physical.mismatch("state_width",3173,len(v))]
    findings = stasis.audit_frame(prefix(frame))
    active = not frame.done and v[6:8]==(9,1) and DOME in v[32:112:2]
    for slot,move in enumerate(v[3168:]):
        offset = 993+52*slot
        living = active and v[offset+1]>0 and not v[offset+4] and not v[offset+5]
        valid = 0<move<len(MOVES) and move==int(move) if living else move==0
        if not valid:
            findings.append(stasis.physical.mismatch("pending_enemy_move_"+str(slot),
                                                     "a known move" if living else 0,move))
    return findings


def audit_transition(before,action,after):
    return stasis.audit_transition(prefix(before),action,prefix(after))
