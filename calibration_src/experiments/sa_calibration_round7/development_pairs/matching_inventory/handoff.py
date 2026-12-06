"""Retain exact prefixes, underlying entities and engine/public actions for the four later development stops."""
from collections import Counter
from pathlib import Path
import json
from ... import campaign
from ...death_family import session as death
from ...deep_state.gremlin_leader import session as leader
from ...shop_range.audit import POT,REL
from ..following_combat.capture import replay,step,legal
from ..v77 import campaign as audited
from . import edition,positions

def snapshot(e,f):
    v=f.state.vector;raw=e._raw;env=e._source._env
    record=dict(page=f.page,gaps=f.action_gaps,hp=list(v[:3]),floor=int(v[3]),act=int(v[4]),public_choices=legal(f),
                engine_steps=f.engine_steps,raw_legal=[i for i,b in enumerate(raw.backend_mask) if b],
                physical_engine_legal=[i for i in range(len(raw.backend_mask)) if env.is_valid(i)],
                held=[[REL.get(x),n] for x,n in death.relics(v)] if hasattr(death,'relics') else [[REL.get(v[i]),v[i+1]] for i in range(32,32+2*int(v[23]),2)],
                potions=[POT.get(n) if n else None for n in v[17:17+int(v[16])]])
    if raw.raw_base[7]:
        physical=death.r3.ordinary.observer().inspect(env);record['monsters']=physical
        rows=death.r3.ordinary.rows(raw.raw_base)
        record['storage_rows']=[list(row[:8]) for row in rows]
        record['published_rows']=[list(row[:8]) for row in death.r3.ordinary.rows(v)]
        record['leader_position_is_in_scope']=leader.encounter(raw.raw_base)
        if record['leader_position_is_in_scope']:
            order=physical['physical_order'];raw_rows=physical['rows']
            record['old_position_checks']=dict(order=order,unique_order=len(set(order))==len(order),within_five=len(order)<=5,
                absent_reserved_slots=[i for i,a in enumerate(raw_rows) if i not in order and (a['id']!='INVALID = 0' or a['max'] or a['hp'])],
                retired_physical_slots=[(i,a['id'],a['targetable'],a['hp'],a['max']) for i,a in enumerate(raw_rows) if i not in order],
                ineligible_ids=[(i,raw_rows[i]['id']) for i in order if 0<=i<3 and raw_rows[i]['id'] not in leader.GREMLINS],
                historical_positions=[p for p,storage in enumerate(order) if storage==-1],
                row_flags=[(i,a['half_dead'],a['escaping'],a['will_escape']) for i,a in enumerate(raw_rows) if a['half_dead'] or a['escaping'] or a['will_escape']])
    return record

def one(i):
    p=positions.HERE;c=campaign.read(p/f'CASE_{i}.json');source=campaign.read(p/f'NATURAL_{i}.json')
    idx,data=audited.worker(c['job'],edition.__name__,2000);r=json.loads(data)
    assert idx==i and r['determinism']['matched'] and r['trace_sha256']==source['trace'] and r['reason']=='unsupported'
    steps=r['actions'];upto=len(steps)-5;e,s,f=replay(edition,c['job'],steps[:upto])
    last=[]
    for n in range(upto,len(steps)+1):
        last.append(dict(actions_executed=n,action_next=steps[n] if n<len(steps) else None,observed=snapshot(e,f)))
        if n<len(steps):f=step(s,f,steps[n])
    assert last[-1]['observed']['public_choices']==[] and last[-1]['observed']['gaps']==tuple(r['cause'])
    dst=p/'followup';dst.mkdir(exist_ok=True)
    campaign.write(dst/f'{i}.json',dict(index=i,job=c['job'],edition=edition.__name__,signature=edition.interface_signature().state_sha256,
                trace_sha256=r['trace_sha256'],deterministic=r['determinism'],full_prefix=steps,last_six_states=last,
                obstacle=r['cause'],post_matching_scope=True))
    print(i,r['engine_floor'],last[-1]['observed'].get('old_position_checks'),flush=True)

if __name__=='__main__':
    for i in (6585,6545,4210,3245):one(i)
