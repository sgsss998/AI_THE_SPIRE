from . import candidate
from pathlib import Path
from ..registered_rewards_and_guardian.originals import suite
HERE=Path(__file__).resolve().parent
if __name__=='__main__':suite(candidate,HERE).run(17)
