from pathlib import Path
import pytest
from .register import exclusive,make_jobs


def test_registration_is_reproducible_and_never_accepts_a_used_native_seed(tmp_path):
    slots={i:dict(seed=k) for i,k in ((0,111),(3333,222),(9999,333))}
    jobs=make_jobs(10000,{1,2},slots,"temporary positive control")
    assert len({r["seed"] for r in jobs})==10000 and not {1,2}&{r["seed"] for r in jobs}
    assert [j["index"] for j in jobs if j["strategy"]=="native_transcript"]==[0,3333,9999]
    assert jobs==make_jobs(10000,{1,2},slots,"temporary positive control")
    with pytest.raises(ValueError):
        make_jobs(10000,{111},slots,"temporary overlap control")
    slots[0]["seed"]=333
    with pytest.raises(ValueError):
        make_jobs(10000,set(),slots,"temporary duplicate control")
    path=tmp_path/"manifest.json"
    exclusive(path,{"version":1})
    with pytest.raises(FileExistsError):
        exclusive(path,{"version":2})
    assert '"version": 1' in path.read_text()
