from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from .. import belt
HERE=Path(__file__).resolve().parent
@lru_cache(maxsize=1)
def reader():
    with TemporaryDirectory() as tmp:return belt.build(tmp,HERE/'smoke.cpp','_r7_hand_escape_clock')
