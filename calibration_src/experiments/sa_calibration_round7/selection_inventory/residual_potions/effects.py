from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from .. import belt
HERE=Path(__file__).resolve().parent
@lru_cache(maxsize=1)
def kernel():
    with TemporaryDirectory() as tmp:return belt.build(tmp,HERE/'effects.cpp','_r7_hand_residual')
