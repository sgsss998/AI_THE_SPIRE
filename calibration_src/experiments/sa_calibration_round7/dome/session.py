"""Keep the two real Slime Boss targets when Runic Dome hides the split icon."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..combat_rewards import split_boss as base
from ..death_family.thief_rewards.observation.build import build

DOME = base.ordinary.schema()["enums"]["RelicId"]["RUNIC_DOME"]+1
HIDDEN = base.ordinary.schema()["enums"]["Intent"]["NONE"]+1
hidden_receipt = _local_dependencies(base.split_receipt,SPLIT_INTENT=HIDDEN)


@lru_cache(maxsize=1)
def reader():
    with TemporaryDirectory() as tmp:
        return build(tmp,Path(__file__).with_name("moves.cpp"),"_r7_dome_moves")


def attach(owner):
    node = owner
    while not isinstance(node,base.ordinary.r3.TransitionSession):
        node = next((vars(node)[k] for k in ("delegate","base","owner") if k in vars(node)),None)
        if node is None:
            raise base.InterfaceMismatch("Missing combat settlement")
    pages = node.pages
    if pages._source is not None or getattr(pages,"_dome_split",False):
        raise base.InterfaceMismatch("Attach before opening the game")
    original = pages._publish
    pending = None

    def publish(frame):
        nonlocal pending
        last = pages._source
        previous = pending
        out = original(frame)
        v = frame.state.vector
        pending = None
        if (frame.done or pages._source is not frame or v[4:9]!=(1,20,9,1,7) or DOME not in v[32:112:2]):
            return out
        e = pages._backing
        raw = e._raw
        if raw is not e._source._current or raw.engine_steps!=frame.engine_steps or v[993:1253]!=raw.raw_base[993:1253]:
            return out
        if v[993]==base.PARENT and v[1000]==HIDDEN:
            item = reader().read(e._source._env,frame.engine_steps)[0]
            if item[:3]==list(v[993:996]) and item[3]==reader().split:
                pending = frame
            return out
        if previous is None or previous is not last:
            return out
        settled = hidden_receipt(last,frame,None,getattr(pages,"_last_action",None))
        if not settled:
            return out
        source = base.ordinary.r3.ordinary.observer().inspect(e._source._env)
        if (source["physical_order"]!=[0,-1,2] or source["alive"]!=2 or source["input"]!=1
                or any(source[k] for k in ("queue","card_queue","end_queued","turn_ended","has_horn","has_specimen"))
                or frame.action_gaps or frame.policy_mask!=frame.supported_actions
                or not base.ordinary.checked_bindings(frame,raw,e._source._env,{1},False)):
            return out
        values = list(out.state.vector)
        values[1045:1097] = settled[1]
        pages._split_boss_row = settled
        pages.phase = base.ordinary.r3.phase.CLEAR
        pages._current = replace(out,state=replace(out.state,vector=tuple(values)),
                                 supported_actions=frame.supported_actions,policy_mask=frame.policy_mask,action_gaps=())
        return pages._current

    pages._dome_split = True
    pages._publish = publish
    return owner
