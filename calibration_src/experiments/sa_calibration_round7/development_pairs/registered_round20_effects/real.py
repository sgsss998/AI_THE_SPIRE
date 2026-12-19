from pathlib import Path
from . import candidate
from ..registered_rewards_and_guardian.originals import suite
HERE=Path(__file__).resolve().parent
if __name__=='__main__':suite(candidate,HERE).run(20)
