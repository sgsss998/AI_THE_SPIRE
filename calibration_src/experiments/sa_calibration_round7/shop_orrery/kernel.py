from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ..death_family.thief_rewards.observation.build import build

@lru_cache(maxsize=1)
def reader():
    with TemporaryDirectory() as folder:
        return build(folder,Path(__file__).with_name('source.cpp'),'_r7_orrery_stock')
