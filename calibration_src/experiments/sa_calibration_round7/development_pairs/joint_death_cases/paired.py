"""Check the exact two seeded physical transitions plus a matched six-damage target probe on all three live positions."""
from functools import lru_cache
from tempfile import TemporaryDirectory
from . import edition,session,source
from ..following_combat.capture import replay,legal,step
from ...death_family.thief_rewards.observation.build import build
from ...death_family import session as battle

@lru_cache
def fixture():
    with TemporaryDirectory() as tmp:return build(tmp,source.HERE/'control.cpp','_r7_split_thorns_fixture')

LABEL={'SPIKE_SLIME_L':'SpikeSlime_L','SPIKE_SLIME_M':'SpikeSlime_M','ACID_SLIME_L':'AcidSlime_L','ACID_SLIME_M':'AcidSlime_M','SLIME_BOSS':'SlimeBoss'}
NAMES={battle.MONSTERS[k]+1:v for k,v in LABEL.items()}

def state(f):
    v=f.state.vector
    return dict(player_hp=int(v[session.FIELD['hp']]),block=int(v[session.FIELD['block']]),
        actors=[(NAMES[z[0]],int(z[1]),int(z[2]),not bool(z[6])) for z in session.split.HOUSE.ROWS(v) if z[0]])

def original(r):
    return dict(player_hp=r['player_hp'],block=r['block'],
        actors=[(z['id'],z['current_hp'],z['max_hp'],z['is_gone']) for z in r['actors']])

def branch(i,thorns):
    p=source.campaign.read(source.HERE/f'CASE_{i}.json');prefix=p['prefix']
    e,s,f=replay(edition,p['job'],prefix[:-2])
    fixture().prepare(e._source._env,thorns)
    f=step(s,f,prefix[-2]);games=source.campaign.read(source.HERE/f'ORIGINAL_{i}_{thorns}.json')['rows']
    assert f.state.vector[session.FIELD['status_thorns']]==thorns
    targets=(0,2,4) if i==566 else (0,1,4)
    assert state(f)==original(games[0]),(i,0,state(f),original(games[0]))
    stages=[dict(actual=state(f),controls=legal(f),retail_command=games[0]['command'],a=170)]
    f=step(s,f,170)
    for j in range(4):
        expected=original(games[j+1]);observed=state(f)
        assert observed==expected,(i,thorns,j+1,expected,observed)
        menu=legal(f);row=dict(actual=observed,controls=menu,retail_command=games[j+1].get('command'))
        stages.append(row)
        if j<3:
            # The controlled next draw is five ordinary Strikes. Check every real target and both unavailable coordinates.
            assert f.policy_mask==f.supported_actions and not f.action_gaps
            assert {t for t in range(5) if 10+10*t in menu}==set(targets),(i,j,menu)
            a=10+10*targets[j];row['a']=a;f=step(s,f,a)
    return dict(index=i,thorns=thorns,frames=stages,
        original_sha256=source.campaign.sha(source.HERE/f'ORIGINAL_{i}_{thorns}.json'))

def run():
    result=[branch(i,t) for i in (566,1054) for t in (3,0)]
    source.campaign.write(source.HERE/'PAIRED.json',dict(signature=edition.interface_signature().state_sha256,
        branches=result,total_frames=sum(len(r['frames']) for r in result),commands=16,legal_target_boards=12))
if __name__=='__main__':run()
