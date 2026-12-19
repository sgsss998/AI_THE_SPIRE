"""The released observation must distinguish swapped prisoners before the same attack."""
from pathlib import Path
from tempfile import TemporaryDirectory
from dataclasses import replace
from experiments.sa_calibration_round6.reference import read,write,sha
from experiments.sa_calibration_round3.fresh.replay import model
from ... import orb_cards as version
from ...oracles import stasis as audit
from ...death_family.thief_rewards.observation.build import build
from ..gremlin_leader.verify import at,step

HERE=Path(__file__).resolve().parent


def main():
    route=read(HERE/"route80.json")
    actions=route["actions"]
    seed=route["seed"]
    engine=version.make_engine()
    session=version.make_session(engine)
    frame=session.reset(seed,ascension=20,final_act=True)
    snapshots={}
    for i,a in enumerate(actions):
        if i in (0,614,615,620,623):
            snapshots[i]=list(frame.state.vector[3152:])
        assert not audit.audit_frame(frame)
        frame=step(session,frame,a)
    assert frame.done and frame.state.vector[3152:]==(0,)*16
    assert not any(snapshots[614]) and not any(snapshots[615])
    assert not any(snapshots[620][:8]) and snapshots[620][8]==18
    assert (snapshots[623][0],snapshots[623][8])==(114,18)
    with TemporaryDirectory() as tmp:
        fixture=build(tmp,HERE/"stasis_pair.cpp","_r7_bronze_stasis_pair")
        cases=[]
        for swapped in (False,True):
            e,s,f=at(version,seed,actions[:622])
            source=e._source
            capture=source._capture
            applied=[]
            def inject():
                if not applied:
                    fixture.prepare(source._env,swapped)
                    applied.append(True)
                return capture()
            source._capture=inject
            try:
                f=step(s,f,actions[622])
            finally:
                del source._capture
            assert applied and not audit.audit_frame(f)
            after=step(s,f,actions[623])
            assert not audit.audit_frame(after) and not any(after.state.vector[3160:])
            cases.append((f,model(after,e)["hand"][-1]))
    (a,ac),(b,bc)=cases
    assert a.state.vector[:3152]==b.state.vector[:3152] and a.supported_actions==b.supported_actions and a.policy_mask==b.policy_mask
    assert a.state.vector[3152:3160]==b.state.vector[3160:] and a.state.vector[3160:]==b.state.vector[3152:3160] and ac!=bc
    bad=replace(a,state=replace(a.state,vector=a.state.vector[:3167]+(a.state.vector[3159],)))
    assert audit.audit_frame(bad)
    write(HERE/"PUBLIC_STASIS.json",dict(interface=version.interface_signature().metadata(),source=sha(HERE/"route80.json"),
          native=sha(HERE/"RETAIL_STASIS.json"),seed=seed,route_length=len(actions),terminal=frame.done,
          stages=snapshots,prior_equal=True,masks_equal=True,different_indices=[i for i,(x,y) in enumerate(zip(a.state.vector,b.state.vector)) if x!=y],
          action=actions[623],returned_cards=[ac,bc],same_instance_negative_control_detected=True))
    print("Same prior observation and action; distinct public prisoners and returned cards",ac,bc)


if __name__=="__main__":
    main()
