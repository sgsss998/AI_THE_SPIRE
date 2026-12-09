"""Find the first arrival at each matching board, before optional belt controls are used."""
from collections import Counter
from pathlib import Path
import json,gzip
from ... import campaign
from ...match_board.observation import faces
from ..following_combat.capture import replay,step,legal
from ..registered_bandit_mask_loot import source as prior,edition as base
from ..registered_event_followups.capture import job_record
from ..matching_inventory import positions as pos
HERE=Path(__file__).resolve().parent
CASES=(3637,4368)
def read(i):
    if i==3637:
        job,_=prior.read();p=prior.HERE/'NATURAL.json.gz';r=json.load(gzip.open(p,'rt'));return job,r,campaign.sha(p)
    return job_record(i)
def arrive(i,module=base):
    job,row,digest=read(i);index=row['first_partial']['step'] if row.get('first_partial') else len(row['actions'])
    # The later A=0 stop can follow a valid potion operation. Start at the first incomplete board.
    line=row['actions'][:index];e,s,f=replay(module,job,line[:-1]);assert f.state.vector[6]==5
    return job,row,digest,line,e,s,f
def collect(i):
    job,row,digest,line,e,s,f=arrive(i);rng=pos.reader().snapshot(e._source._env)['card'];f=step(s,f,line[-1]);v=f.state.vector
    assert pos.GAP in f.action_gaps
    supplied=faces(e,f);ids=e._source._backend.CARD_IDS
    cards=[[ids[int(k)-1],int(u)] for k,u in zip(supplied[::2],supplied[1::2])]
    assert len(cards)==12 and all(n%2==0 for n in Counter(map(tuple,cards)).values())
    data=dict(index=i,seed=job['seed'],job=job,prefix=line,source=digest,original_stop=len(row['actions']),floor=int(v[3]),act=int(v[4]),hp=list(v[:3]),
              card_rng=[int(rng[1]),int(rng[2]),int(rng[0])],relics=[[pos.REL[k],n] for k,n in pos.relics(v)],
              belt=[pos.POT[k] if k else None for k in v[17:17+int(v[16])]],keys=list(v[12:15]),
              deck=[[ids[k-1],u] for k,u in pos.deck(v)],layout=cards,prior_public=legal(f),gap=list(f.action_gaps))
    campaign.write(HERE/f'CASE_{i}.json',data)
    print(i,len(line),data['relics'],data['belt'],data['prior_public'],cards,flush=True)
if __name__=='__main__':
    for i in CASES:collect(i)
