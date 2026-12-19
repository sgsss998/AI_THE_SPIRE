"""Read the exact event decision and victory cursors before any entered reward is observed."""
import json,gzip
from pathlib import Path
from tempfile import TemporaryDirectory
from ... import campaign
from ..registered_library_effects import source as books,edition as parent
from ..mushroom_statue_loot import source as old
from ..masked_bandits.loot import session as masks
from ..following_combat.capture import replay,step
from ...grids.session import EVENT
HERE=Path(__file__).resolve().parent
def read():
    saved=books.HERE/'RUN_3637.json.gz'
    with gzip.open(saved,'rt') as fp:route=json.load(fp)
    job=campaign.read(books.HERE/'SOURCE_3637.json')['job'];return job,route
def recover():
    job,route=read();e,s,f=replay(parent,job,[])
    with TemporaryDirectory() as t:rng=old.build(t,old.HERE/'inspector.cpp','_r7_fungi_source')
    def random():
        d=rng.state(e._source._env)
        for k in ('card','misc','potion'):d[k]=[int(w)%(1<<64) if j<2 else int(w) for j,w in enumerate(d[k])]
        return d
    event=None;last=None
    for j,a in enumerate(route['actions']):
        if int(f.state.vector[9])==EVENT['MASKED_BANDITS'] and event is None:
            event=dict(i=j,a=a,words=random(),stats=list(f.state.vector[:26]))
        if j==len(route['actions'])-1:last=dict(i=j,a=a,words=random(),stats=list(f.state.vector[:26]))
        f=step(s,f,a)
    assert event and last and f.page=='REWARD_UNVERIFIED' and not any(f.supported_actions)
    after=campaign.read(books.HERE/'FOLLOWING.json')['frame'];v=f.state.vector
    assert e._raw.packet_sha256==after['packet'] and after['resources']==list(v[:26])
    raw=e._raw.raw_base
    choices=[list(raw[322+6*j:328+6*j]) for j in range(len(after['choices']))]
    assert [int(x[0]) for x in choices]==[4,1,1,1,2,3,6]
    assert [m['id'] for m in masks.rewards.enemy_receipt(e._source._env,f.engine_steps)]==['POINTY','ROMEO','BEAR']
    record=dict(job=job,source=campaign.sha(books.HERE/'RUN_3637.json.gz'),packet=after['packet'],event=event,last=last,
                after=random(),stats=list(v[:26]),deck=after['deck'],held=[(books.city.previous.relic_class(name),n) for name,n in after['relics']],
                belt=after['belt'],rows=choices,original_inputs=len(route['actions']))
    campaign.write(HERE/'SOURCE.json',record);print(event['i'],last['i'],event['a'],last['a'],choices,flush=True)
if __name__=='__main__':recover()
