"""Finish a mandatory single-card discard after choosing a card in the survival policy."""
from pathlib import Path

from experiments.sa_calibration_round5.reference import write
from . import shrine_choices
from .triage import rows
from .wall.verify import step

HERE=Path(__file__).resolve().parent


def committed_discard(frame):
    v=frame.state.vector
    return (v[7] and v[26:29]==(21,1,1) and frame.supported_actions[172]
            and frame.supported_actions[179])


def diagnose():
    records=[]
    for _,r in rows(HERE/"runs/replay-pilot-v10"):
        if r["reason"]!="cap":
            continue
        assert r["strategy"]=="survival"
        last=r["stop"]["after"]
        w=dict(last["state_nonzero"])
        assert [w.get(i,0) for i in (26,27,28)]==[21,1,1] and 172 in last["legal"]
        e=shrine_choices.make_engine()
        s=shrine_choices.make_session(e)
        frame=s.reset(r["seed"])
        for i,a in enumerate(r["actions"]):
            if committed_discard(frame) and a!=172:
                selected=e._source._current.hand_order.selected
                assert len(selected)==1
                before=frame.state.vector
                after=step(s,frame,172)
                assert not e._source._current.hand_order.active and after.state.vector[:6]==before[:6]
                records.append(dict(seed=r["seed"],first_finish_available=i,old_action=a,corrected_action=172,
                                    old_cap=len(r["actions"]),next_legal=[k for k,on in enumerate(after.supported_actions) if on]))
                break
            frame=step(s,frame,a)
        else:
            raise AssertionError(r["seed"])
    assert len(records)==23
    write(HERE/"runs/replay-pilot-v10/CONFIRM.json",dict(cases=records,
          evidence="All capped runs still had a selected physical card and an enabled Confirm. Sending it at the earlier recorded decision ended the picker."))
    print(len(records),"historical caps independently exited the real discard decision")


if __name__=="__main__":
    diagnose()
