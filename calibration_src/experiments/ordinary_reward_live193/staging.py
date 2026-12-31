"""Reserve two new, same-wallet Silent A20 fixtures; keep original seed and game untouched."""
from pathlib import Path
from experiments.common_relic193 import native as original

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
CASES={kind:(f'compact_fixture_ordinary_reward_seed{seed}',f'ordinary_rewards_{kind}',encoded,seed)
       for kind,seed,encoded in (('whetstone',35,'10'),('nunchaku',36,'11'))}

if __name__=='__main__':
    original.HERE=HERE
    original.CASES=CASES
    original.stage()
