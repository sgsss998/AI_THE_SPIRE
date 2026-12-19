"""Compare the original power to the underlying actual enemy moves and probe the existing full S for aliasing."""
import gzip
import json
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
from ... import campaign
from ...death_family.thief_rewards.observation.build import build
from ..natural_act_four import arena
from ...deep_state.natural import run as route
from ..registered_bell_hand_and_rewards import edition

HERE=Path(__file__).resolve().parent
SOURCE=arena.HERE/'original-inputs-991784430-heart-full.jsonl.raw.gz'
SEED=991784430

@lru_cache
def reader():
    with TemporaryDirectory() as temp:return build(temp,HERE/'moves.cpp','_r7_shape_timer')

def original():
    data={}
    with gzip.open(SOURCE,'rt') as file:
        for r in map(json.loads,file):
            g=r['source']['game_state']
            if g['floor']!=42 or not g.get('combat_state'):continue
            monsters=g['combat_state']['monsters']
            values=[]
            for m in monsters:
                amt=[p['amount'] for p in m['powers'] if p['id']=='Explosive']
                values.append(amt[0] if amt and not m.get('is_gone') else 0)
            data[r['step']]=dict(values=values+[0]*(5-len(values)),turn=g['combat_state']['turn'])
    return data

def play():
    plan=campaign.read(arena.HERE/'ACT4_FURTHEST.json')
    assert plan['seed']==SEED
    e=edition.make_engine();s=edition.make_session(e);f=s.reset(SEED,ascension=20,final_act=True)
    return plan['actions'],e,s,f

def run():
    original_states=original();actions,e,s,f=play();rows=[]
    for i in range(max(original_states)+1):
        if i in original_states:
            actual=original_states[i]
            raw=reader().read(e._source._env,f.engine_steps)
            ticks=[r[-1] for r in raw];assert ticks==actual['values'],(i,ticks,actual)
            rows.append(dict(step=i,original_turn=actual['turn'],public_turn=int(f.state.vector[902])+1,
                original_ticks=actual['values'],physical_moves=raw))
        if i<max(original_states):f=route.step(s,f,actions[i])
    assert {max(d['original_ticks']) for d in rows}=={0,1,2,3}
    campaign.write(HERE/'ACTUAL.json',dict(seed=SEED,source=campaign.sha(SOURCE),interface=edition.interface_signature().state_sha256,rows=rows))
    print(len(rows),flush=True)

def pair():
    with TemporaryDirectory() as temp:mutate=build(temp,HERE/'collision.cpp','_r7_shape_history_pair')
    samples=[]
    # The next input is a player card on the first Exploder turn, so it cannot legitimately advance the enemy's turn.
    for previous in (False,True):
        actions,e,s,f=play()
        for a in actions[:581]:f=route.step(s,f,a)
        assert f.state.vector[3]==42 and f.state.vector[902]==0
        raw=e._source
        mutate.set_previous_slam(raw._env,2,previous)
        f=route.step(s,f,actions[581])
        history=reader().read(raw._env,f.engine_steps)
        samples.append((f.state.vector,f.supported_actions,history))
    left,right=samples
    differences=[i for i,(a,b) in enumerate(zip(left[0],right[0],strict=True)) if a!=b]
    assert left[1]==right[1] and [left[2][2][-1],right[2][2][-1]]==[3,2]
    assert not differences,(differences[:40],left[2],right[2])
    campaign.write(HERE/'PAIR.json',dict(constructed=True,changed='previous Exploder move only',before_player_turn=1,decision_index=582,
        same_S=len(left[0]),same_A=len(left[1]),old_digest=sha256(pack('<3652f',*left[0])).hexdigest(),old_differences=differences,
        turns=[left[2][2],right[2][2]]))
    print('constructed',len(left[0]),len(left[1]),flush=True)
if __name__=='__main__':
    import sys
    if sys.argv[1:] == ['pair']:pair()
    else:run()
