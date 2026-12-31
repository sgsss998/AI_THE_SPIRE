"""Repeat all three old action prefixes on the combined candidate."""
from pathlib import Path
from ..registered_dot81_local_followup.run import replay_cases
from . import edition

if __name__ == "__main__":
    replay_cases(edition, Path(__file__).resolve().parent, (2651, 9111, 9266))
