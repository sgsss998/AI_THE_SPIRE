"""Replay every R6 discovery exception with the original sequence of model decisions."""
from importlib import import_module
from pathlib import Path
import argparse

from experiments.sa_calibration_round5.reference import write
from .triage import rows,RUNS
from .wall.verify import step


def verify(edition):
    module=import_module(edition)
    signed=module.interface_signature().metadata()
    checked=[]
    for shard,row in rows(RUNS/"discovery-r6"):
        if row["reason"] not in ("endpoint_error","step_error"):
            continue
        engine=module.make_engine()
        session=module.make_session(engine)
        frame=session.reset(row["seed"])
        for a in row["actions"]:
            assert frame.supported_actions[a]
            frame=step(session,frame,a)
        if row["reason"]=="endpoint_error":
            assert frame.done and frame.state.vector[0]==0 and not any(frame.supported_actions) and engine._source._env.lost
            correction=dict(result="loss",floor=frame.state.vector[3],hp=frame.state.vector[0])
        else:
            action=row["stop"]["action"]
            assert frame.page=="SHOP_SCREEN" and action==106
            before=frame.state.vector
            f=step(session,frame,action)
            after=f.state.vector
            assert f.page==frame.page and before[:18]==after[:18] and before[18] and not after[18]
            assert before[19:26]==after[19:26] and before[32:112]==after[32:112] and before[706:898]==after[706:898]
            assert f.supported_actions[178]
            g=step(session,f,178)
            assert not g.done and any(g.supported_actions)
            correction=dict(result="discard_then_leave_merchant",slots_before=before[17:19],slots_after=after[17:19],
                            next_page=g.page,gold=after[2])
        checked.append(dict(seed=row["seed"],shard=shard,old_exception=row["cause"][-1],
                            accepted_prefix=len(row["actions"]),correction=correction))
    assert len(checked)==8
    write(Path(__file__).resolve().parent/"oracles"/("discovery-errors-"+signed["state_sha256"][:12]+".json"),
          dict(interface=signed,cases=checked))
    print("All eight exceptional R6 paths reproduced and corrected")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("edition")
    verify(p.parse_args().edition)
