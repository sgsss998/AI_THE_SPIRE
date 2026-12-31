"""Pin actual hidden moves and RNG at both sides of the registered public end-turn."""
from functools import lru_cache
from tempfile import TemporaryDirectory
from . import source
from ...death_family.thief_rewards.observation.build import build
@lru_cache
def observer():
    with TemporaryDirectory() as t:return build(t,source.HERE/'physical.cpp','_three_shapes_physical')
def read(e):
    r=observer().read(e._source._env)
    for k in ('ai','shuffle','card'):r[k]=[v%(1<<64) if j<2 else v for j,v in enumerate(r[k])]
    return r
def run():
    job,actions=source.inputs();e,s,f=source.replay(source.edition,job,actions[:-1]);old=read(e)
    f=source.step(s,f,actions[-1]);now=read(e)
    source.campaign.write(source.HERE/'MOVES.json',dict(case=source.campaign.sha(source.HERE/'CASE.json'),before=old,after=now))
    print(old,now,flush=True)
if __name__=='__main__':run()
