"""Same entire old state and legal actions, different damage after ending the turn."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments.sa_calibration_round6.reference import read,write,sha
from .. import hidden_enemy_moves as runtime
from ..campaign import RUNS
from ..triage import rows
from ..oracles import dome
from ..death_family.verify import to,step
from ..death_family.thief_rewards.observation.build import build

HERE = Path(__file__).resolve().parent
SEED = 2730160568601386960


def case(module, fixture, actions, roll):
    e,s,f = to(module,SEED,actions[:3])
    source = e._source
    capture = source._capture
    fired = []
    def inject():
        if not fired:
            fired.append(fixture.prepare(source._env,roll))
        return capture()
    source._capture = inject
    try:
        before = step(s,f,actions[3])
    finally:
        del source._capture
    assert len(fired)==1 and before.state.vector[3]==1 and before.state.vector[902]==0
    after = step(s,before,170)
    return before,after


def run():
    original = read(HERE/"ORIGINAL.json")
    assert original["native_move_counts"]=={"1":30,"4":70}
    record = next(r for _,r in rows(RUNS/"discovery-300-v30") if r["seed"]==SEED)
    with TemporaryDirectory() as work:
        fixture = build(work,HERE/"pair.cpp","_r7_dome_pair")
        (a,x),(b,y) = [case(runtime,fixture,record["actions"],roll) for roll in (0,99)]
    assert all(not dome.audit_frame(f) for f in (a,b,x,y))
    assert a.state.vector[:3168]==b.state.vector[:3168] and a.policy_mask==b.policy_mask==a.supported_actions==b.supported_actions
    changed = [i for i,(aa,bb) in enumerate(zip(a.state.vector,b.state.vector)) if aa!=bb]
    assert changed==[3169] and [dome.MOVES[f.state.vector[3169]] for f in (a,b)]==["SPIKE_SLIME_M_FLAME_TACKLE","SPIKE_SLIME_M_LICK"]
    assert a.state.vector[0]==b.state.vector[0]==59 and x.state.vector[0]==49 and y.state.vector[0]==59
    negative = replace(a,state=replace(a.state,vector=a.state.vector[:3169]+(0,)+a.state.vector[3170:]))
    assert dome.audit_frame(negative)[-1]["kind"]=="pending_enemy_move_1"
    write(HERE/"RESULT.json",dict(seed=SEED,interface=runtime.interface_signature().metadata(),source=sha(HERE/"ORIGINAL.json"),
        initial_prefix=record["actions"][:4],old_equal=True,same_legal_actions=True,controlled_rolls=[0,99],
        moved_slots=changed,whole_observations=[list(f.state.vector[3168:]) for f in (a,b)],
        selected_action=170,hp_before=59,hp_after=[int(x.state.vector[0]),int(y.state.vector[0])],zeroed_move_detected=True))
    print("Identical old 3,168 values and 193 controls; turn ended at 49 or 59 HP")


if __name__=="__main__":
    run()
