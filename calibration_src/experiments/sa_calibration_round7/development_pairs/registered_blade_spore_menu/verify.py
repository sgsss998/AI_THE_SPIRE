"""Compare all four original moves, card objects, resource changes and three random streams."""
import gzip
import json
from pathlib import Path
from ..registered_corpse_hand_selection import paired
from ..following_combat.capture import replay, step
from ..registered_wing_and_split import run as driver
from experiments.ordinary_reward_hooks193.audit import RETAIL
from ... import campaign
from . import candidate

HERE=Path(__file__).resolve().parent
ACTIONS={'initial':None,'blade':0,'block1':1,'block2':2,'end':170}

def compare_branch(module,label):
    case=campaign.read(HERE/'CASE_334.json')
    prefix=json.load(gzip.open(HERE/'MAC_previous.json.gz'))['actions'][:94]
    record=HERE/f'RETAIL_334_{label}.json.gz';original=json.load(gzip.open(record))
    assert original['source']==RETAIL and original['status']=='settled' and original['position']==campaign.sha(HERE/'CASE_334.json')
    e,s,f=replay(module,case['job'],prefix);lookup={};results=[]
    for i,row in enumerate(original['rows']):
        if i:
            action=case['action'] if i==1 else ACTIONS[label]
            if not f.supported_actions[action]:
                results.append(dict(unavailable=action,gaps=f.action_gaps))
                break
            prev=f;f=step(s,f,action)
            assert not module.checks.audit_transition(prev,action,f)
        assert not module.checks.audit_frame(f)
        if label=='blade' and i==2:
            # Blade Dance+ makes four new cards in order in hand. Record the new UUIDs
            # only after checking this separate observation and its four distinct IDs.
            new=[v for v in row['witness']['hand'] if v[0] not in lookup]
            cards=paired.old.old.source.snapshot(e,f)['piles'][0][-4:]
            assert len(new)==len(cards)==4 and len({x[0] for x in new})==len({x[1] for x in cards})==4
            assert all(o[1]=='Shiv' and n[1] not in lookup.values() for o,n in zip(new,cards))
            for o,n in zip(new,cards):lookup[o[0]]=n[1]
        if label=='end' and i==2:
            # Spike Slime's attack inserts one Slimed into the discard pile.
            generated=[c for c in row['witness']['discard'] if c[0] not in lookup]
            snapshot=paired.old.old.source.snapshot(e,f)
            native=snapshot['piles'][1][-1]
            assert len(generated)==1 and generated[0]==row['witness']['discard'][-1]
            assert generated[0][1]==snapshot['names'][native[0]-1]=='Slimed' and native[1] not in lookup.values()
            lookup[generated[0][0]]=native[1]
        diffs,rights=paired.compare(e,f,row,lookup,i==0)
        results.append(dict(command=row['command'],actions=rights,hp=row['hp'],energy=row['player']['energy'],
            block=row['player']['block'],turn=row['turn'],differences=diffs))
    return dict(original=campaign.sha(record),objects=len(lookup),steps=results)

def run():
    result={label:compare_branch(candidate,label) for label in ACTIONS}
    bad=[(name,step) for name,b in result.items() for step in b['steps'] if step.get('differences') or step.get('unavailable') is not None]
    if bad:raise AssertionError(bad)
    campaign.write(HERE/'PAIRED.json',dict(version=candidate.interface_signature().state_sha256,source=RETAIL,branches=result,
        states=sum(len(b['steps']) for b in result.values()),inputs=sum(len(b['steps'])-1 for b in result.values())))
    job=campaign.read(HERE/'CASE_334.json')['job']
    _,raw=driver.suite(candidate.__name__).campaign.worker(job,candidate.__name__,2000);row=json.loads(raw)
    assert row['determinism']['matched']
    (HERE/'MAC_repaired.json.gz').write_bytes(gzip.compress(raw.encode(),mtime=0))
if __name__=='__main__':run()
