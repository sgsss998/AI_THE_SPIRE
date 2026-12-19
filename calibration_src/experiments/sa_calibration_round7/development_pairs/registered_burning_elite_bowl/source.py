"""Capture the old candidate's failure and rerun the same fixed policy in the repaired candidate."""
import gzip
import json
from pathlib import Path
from . import candidate
from ..registered_dot81_three_fixes import edition as previous
from ..registered_wing_and_split import run as suite
from ..following_combat.capture import legal, replay, step
from ..bowl_doll_followups import paired

HERE=Path(__file__).resolve().parent
JOB=dict(index=419,seed=8747049610979401945,strategy='early_burning_elite',
    process_rng=dict(initial_words=[12483713138517810361,3533257157577341195],shop_pitch=True,source='synthetic_process'))

def campaign(module):
    _,raw=suite.suite(module.__name__).campaign.worker(JOB,module.__name__,2000)
    return json.loads(raw)

def position(owner,engine,frame):
    v=frame.state.vector; ids=engine._source._backend.CARD_IDS
    return dict(stats=list(map(int,v[:26])),rights=legal(frame),ops=owner.choices,rows=[list(map(int,r)) for r in owner.rows],
        deck=[[ids[i-1],u] for i,u in paired.source.deck(v)],
        relics=[[paired.native_relic(i),count-1] for i,count in paired.source.relics(v)],
        cards=[[ids[int(r[1])-1],int(r[2])] for r in owner.rows if r[0]==1],
        potion=next((paired.source.POTIONS[int(r[1])] for r in owner.rows if r[0]==3),None))

def run():
    old=campaign(previous);acts=old['actions']
    assert old['reason']=='step_error' and len(acts)==178 and old['engine_floor']==8
    e,s,f=replay(previous,JOB,acts[:-2])
    states={}
    for i in range(len(acts)-2,len(acts)+1):
        states[i]=position(e._inner.delegate._reward,e,f)
        if i<len(acts): f=step(s,f,acts[i])
    assert states[178]['rights']==[110,111,112,171]
    try:step(s,f,110)
    except Exception as error:
        assert str(error)=='Changed burning elite reward row'
        reward=e._inner.delegate._reward
        result=dict(job=JOB,inputs=acts,states=states,stop=str(error),relic=paired.native_relic(167),
            source_version=previous.interface_signature().state_sha256,
            after_failed=[list(map(int,reward.p.base[k:k+6])) for k in range(322,706,6) if reward.p.base[k]])
    else:raise AssertionError('Old candidate accepted the registered unsupported action')
    assert json.loads(json.dumps(result))==json.loads((HERE/'CASE_419.json').read_bytes())
    new=campaign(candidate)
    assert new['actions'][:178]==acts and new['actions'][178]==110 and new['reason']=='loss' and new['first_issue'] is None
    save_campaigns(old,new)

def save_campaigns(old,new):
    for label,row in [('previous',old),('repaired',new)]:
        (HERE/f'MAC_{label}.json.gz').write_bytes(gzip.compress(json.dumps(row,separators=(',',':')).encode(),mtime=0))
if __name__=='__main__':run()
