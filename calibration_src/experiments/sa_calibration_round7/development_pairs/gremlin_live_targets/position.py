from pathlib import Path
from tempfile import TemporaryDirectory
from ..gremlin_second_summon import position,edition
from ..following_combat.capture import replay,step
HERE=Path(__file__).resolve().parent
campaign=position.campaign
if __name__=='__main__':
    route=campaign.read(position.MATCH/'followup/6585.json');actions=campaign.read(position.HERE/'NATURAL.json')['actions'];assert len(actions)==376
    with TemporaryDirectory() as tmp:read=position.build(tmp,position.HERE/'rng.cpp','_r7_leader_rng')
    e,s,f=replay(edition,route['job'],actions[:-1]);before=read.read(e._source._env);g=step(s,f,actions[-1]);after=read.read(e._source._env)
    campaign.write(HERE/'POSITION.json',dict(job=route['job'],step=376,before=before,after=after,prefix_source=campaign.sha(position.HERE/'NATURAL.json')))
