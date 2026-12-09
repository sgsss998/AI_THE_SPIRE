"""Reproduce the three original warnings with the fixed seed, original process words and every actual policy input."""
import gzip,json
from pathlib import Path
from ... import campaign,campfire_event_and_nightmare as base
from ..following_combat.capture import legal,step,replay
from ..matching_inventory.handoff import snapshot
HERE=Path(__file__).resolve().parent
SIGNED='1c5deeb2fa6bbd11649a8a28dbb123c30e324e65dd96b1f09e80361607a075e5'
def original():
    p=campaign.HERE/'regression'/SIGNED/'games.jsonl.gz'
    with gzip.open(p,'rt') as f:
        row=next(row for line in f if (row:=json.loads(line))['seed']==4000025)
    words=row['process_rng']
    return row,dict(seed=row['seed'],process_rng=dict(initial_words=words['process_initial_words'],shop_pitch=words['audible_purchase']))
def visit():
    row,job=original();e,s,f=replay(base,job,[]);collected=[];last=None
    for i,a in enumerate(row['actions']+[None]):
        if f.action_gaps or f.page.startswith('SERPENT_') or 'ESCAPE' in f.page or f.state.vector[9]==20:
            z=snapshot(e,f);collected.append(dict(index=i,page=f.page,source=f.state.vector[6:10],belt=z['potions'],hp=z['hp'],held=z['held'],floor=z['floor'],gaps=f.action_gaps,aid=a,legal=legal(f),previous=last,engine_steps=f.engine_steps))
        if a is not None:
            last=dict(index=i,aid=a,page=f.page);f=step(s,f,a)
    campaign.write(HERE/'BASELINE.json',dict(seed=job['seed'],job=job,actions=row['actions'],source_signature=base.interface_signature().state_sha256,observed=collected))
    for z in collected:print(z['index'],z['floor'],z['page'],z['gaps'],z['aid'],z['legal'],z['belt'],z['hp'],flush=True)
if __name__=='__main__':visit()
