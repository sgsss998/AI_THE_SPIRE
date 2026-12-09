"""Restore the registered last decision, including the physical deck and dedicated reward streams."""
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_stone_boss_loot import source as original
from ..registered_adventurer_rewards.source import files, loot, chest
HERE = Path(__file__).resolve().parent
CASES = (3245,)
run = bind(original.run, HERE=HERE)
if __name__ == "__main__":
    run(3245)
