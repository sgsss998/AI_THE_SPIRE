"""Restore the observed elite drops and let the original engine resolve every subsequent choice."""
import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..bowl_doll_followups import source as prior
from ..event_deck_selection import live
from ..joint_reward_stops import source

HERE=Path(__file__).resolve().parent
CASE=source.HERE/'CASE_1026.json'
PLANS={'first':['relic','card','take0','gold','leave'],
       'second':['card','take1','gold','relic','leave'],
       'third':['card','try0','take2','drop0','relic','leave'],
       'skip':['card','back','relic','leave'],'gold':['gold','leave'],'leave':['leave']}

def modified(path,changes):
    body=path.read_text()
    for before,after in changes:
        if body.count(before)!=1:raise ValueError((path.name,before))
        body=body.replace(before,after)
    return body

def run(label):
    case=source.campaign.read(CASE);job=case['job']
    engine,_,_=source.replay(source.edition,job,case['actions'])
    cfg=dict(stats=case['stats'],keys=case['stats'][12:15],deck=case['deck'],belt=case['belt'],
        choices=PLANS[label],seed=str(job['seed']),held=[[prior.relic_class(k),v] for k,v in case['held']],
        gold=next(row[1] for row in case['rows'] if row[0]==4),
        cards=[[engine._source._backend.CARD_IDS[row[1]-1],row[2]] for row in case['rows'] if row[0]==1])
    java=modified(prior.HERE/'RecoveredOffer.java',[
        ('MonsterRoom room=new MonsterRoom();','com.megacrit.cardcrawl.rooms.MonsterRoomElite room=new com.megacrit.cardcrawl.rooms.MonsterRoomElite();'),
        ('new RewardItem(PotionHelper.getPotion(cfg.get("reward_potion").getAsString()))',
         'new RewardItem(new com.megacrit.cardcrawl.relics.IncenseBurner())')])
    peer=modified(prior.HERE/'peer.py',[("('card','bowl','gold','potion','key')","('card','bowl','gold','potion','key','relic')")])
    def prepare(root,display):
        (root/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.recovered='+str(root/'start')]
    with TemporaryDirectory() as temp:
        src=Path(temp)/'RecoveredOffer.java';src.write_text(java)
        py=Path(temp)/'elite_peer.py';py.write_text(peer)
        out=live.run(job['seed'],'elite-incense-'+label,[src],py,prepare)
    assert out['status']=='settled' and len(out['rows'])==len(PLANS[label])+1
    assert out['rows'][0]['options']==['gold','relic','card']
    out.update(plan=PLANS[label],physical_start=case['packet'],case=source.campaign.sha(CASE),peer=hashlib.sha256(peer.encode()).hexdigest())
    source.campaign.write(HERE/f'RETAIL_{label}.json',out)
    print(label,len(out['rows']),flush=True)
if __name__=='__main__':
    for label in sys.argv[1:] or PLANS:run(label)
