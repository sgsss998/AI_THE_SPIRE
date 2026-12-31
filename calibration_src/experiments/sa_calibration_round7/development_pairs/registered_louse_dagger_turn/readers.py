from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ...death_family.thief_rewards.observation.build import build
HERE=Path(__file__).resolve().parent
@lru_cache
def pending():
    with TemporaryDirectory() as tmp:return build(tmp,HERE/'queue.cpp','_r7_picker_curl_queue')
