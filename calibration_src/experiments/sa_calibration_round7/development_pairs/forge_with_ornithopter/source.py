import gzip
import json
from pathlib import Path
from ... import campaign
from ...combat_edges.last_stops.choices.session import cards
from ...death_family import session as corpses
from ...ordinary_pairs.brew import session as brew
from ...event_results.session import relics
from ...shop_range.audit import POT,REL
from ..fixed_hand_bottles.session import reader
from ..following_combat.capture import replay,step,legal
from ..discovery_boss_healing import edition as parent,sources
HERE=Path(__file__).resolve().parent
SOURCE=sources.HERE
def inputs():
    job=next(c['job'] for c in sources.cases() if c['index']==4939)
    row=json.load(gzip.open(SOURCE/'route-4939.json.gz'));return job,row
def at(mod,i):
    job,row=inputs();return replay(mod,job,row['actions'][:i])
def run():
    job,g=inputs();e,s,f=at(parent,81);rows=[]
    for i in range(81,86):
        raw=e._raw;v=f.state.vector;env=e._source._env
        ids=e._source._backend.CARD_IDS
        seq=lambda pile:[[ids[c[0]-1],*c[1:]] for c in pile]
        cs=cards(e);w=corpses.r3.ordinary.observer().inspect(env)
        result=dict(seed=job['seed'],index=i,action=g['actions'][i],page=f.page,flags=f.action_gaps,mask=legal(f),
            selection=dict(raw.choice_metadata['selection']),order=[raw.hand_order.remaining,raw.hand_order.selected],slots=seq(cs[0]),discard=seq(cs[1]),
            draw=seq(cs[2]),hp=v[:3],turn=v[902],corpses=w,extra_queue=v[3173:3223],rng=list(map(str,brew.reader().stream(env))),
            relics=relics(v),names=[REL[k] for k,_ in relics(v)],exhaust=seq(reader().exhaust(env)),vitals=reader().position(env),
            belt=v[17:22],potion_names=[POT.get(z) for z in v[17:19]],original_intent_damage=int(v[1001]),packet=raw.packet_sha256)
        print(i,result['action'],[r[0] for r in result['slots']],result['names'],[(b['id'],b['hp']) for b in w['rows']],result['vitals'],flush=True)
        rows.append(result);f=step(s,f,g['actions'][i])
    campaign.write(HERE/'SOURCE.json',dict(parent=parent.interface_signature().state_sha256,archive=campaign.sha(SOURCE/'route-4939.json.gz'),job=job,rows=rows))
if __name__=='__main__':run()
