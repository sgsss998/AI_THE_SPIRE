from pathlib import Path
from tempfile import TemporaryDirectory
from .. import edition as parent,original as stage
from ...mushroom_statue_loot import source as old
from ...following_combat.capture import replay,step
from ....shop_range.audit import POT,REL
from ....event_results import session as game

HERE=Path(__file__).resolve().parent
CASE=stage.HERE/'SUCCESSOR_REWARD.json'
campaign=stage.campaign

def prepare():
    case=campaign.read(CASE);e,s,f=replay(parent,case['job'],[]);route=case['inputs'];cursors=[]
    with TemporaryDirectory() as t:probe=old.build(t,old.HERE/'inspector.cpp','_r7_fungi_source')
    def words():
        d=probe.state(e._source._env)
        for k in ('card','misc','potion'):d[k]=[int(w)%(1<<64) if j<2 else int(w) for j,w in enumerate(d[k])]
        return d
    for i,a in enumerate(route):
        if f.state.vector[3]==7 and (f.state.vector[9]==old.EVENT or 'MUSHROOM' in f.page or i==len(route)-1):
            cursors.append(dict(i=i,page=f.page,words=words()))
        f=step(s,f,a)
    assert f.page=='REWARD_UNVERIFIED' and e._raw.packet_sha256==case['packet']
    names=e._source._backend.CARD_IDS
    report=dict(job=case['job'],case=campaign.sha(CASE),before=cursors,after=words(),
        deck=[(names[int(k)-1],n) for k,n in game.deck(f.state.vector)],
        relics=[(REL[k],n) for k,n in game.relics(f.state.vector)],
        bottle=POT[next(int(g['parameters'][0]) for g in case['goods'] if g['kind']=='POTION')])
    campaign.write(HERE/'SOURCE.json',report);print(report['before'],report['bottle'])
if __name__=='__main__':prepare()
