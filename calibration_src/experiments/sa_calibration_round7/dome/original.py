"""Read the actual game's first move for all 100 possible medium spike-slime rolls."""
from pathlib import Path
from collections import Counter
from ..deep_state.gremlin_leader.original import execute
from experiments.ordinary_reward_hooks193.audit import RETAIL
from experiments.sa_calibration_round6.reference import write

HERE = Path(__file__).resolve().parent


def run():
    output = execute(HERE/"RetailDome.java","RetailDome",("monsters.exordium.SpikeSlime_M","cards.DamageInfo"))
    cases = [line.split("\t")[1:] for line in output.splitlines() if line.startswith("MOVE\t")]
    assert len(cases)==100
    assert all((int(a),int(b))==(i,1 if i<30 else 4) for i,(a,b,_) in enumerate(cases))
    write(HERE/"ORIGINAL.json",dict(jar_sha256=RETAIL,method="SpikeSlime_M.getMove",ascension=20,
        scope="First move, empty move history; original code selects one of two actions.",
        native_move_counts=dict(Counter(x[1] for x in cases)),rolls=cases))


if __name__ == "__main__":
    run()
