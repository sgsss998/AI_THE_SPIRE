import gzip,json
from pathlib import Path
from ... import campaign,campfire_event_and_nightmare as OLD
from ...wall.verify import legal
from ...combat_edges.last_stops.choices.session import cards
from ...death_family import session as corpses
from ..following_combat.capture import replay,step
from ..fixed_bowl.source import ARCHIVE
HERE=Path(__file__).resolve().parent
SEEDS=(3000036,7000006,17000036)
def registered(seed):
    receipt=next(c for c in campaign.read(ARCHIVE/'PHYSICAL_PARTIAL_MENUS.json')['cases'] if c['seed']==seed)
    with gzip.open(ARCHIVE/'games.jsonl.gz','rt') as stream:game=next(q for l in stream if (q:=json.loads(l))['seed']==seed)
    o=receipt['job'];return receipt,game,dict(seed=seed,process_rng={k:o[k] for k in ('initial_words','shop_pitch')})
def at(seed,index,edition=OLD):
    _,g,j=registered(seed);return replay(edition,j,g['actions'][:index])
def expose():
    rows=[]
    for seed in SEEDS:
        d,g,j=registered(seed);first=d['partial_menus'][0]['index'];last=d['partial_menus'][-1]['index']
        e,s,f=at(seed,first-1)
        for i in range(first-1,last+2):
            r=e._raw;v=f.state.vector;cs=cards(e);ids=e._source._backend.CARD_IDS
            seq=lambda pile:[[ids[c[0]-1],*c[1:]] for c in pile]
            w=corpses.r3.ordinary.observer().inspect(e._source._env)
            rows.append(dict(seed=seed,index=i,action=g['actions'][i],page=f.page,flags=f.action_gaps,
                mask=legal(f),selection=dict(r.choice_metadata['selection']),order=[r.hand_order.remaining,r.hand_order.selected],
                slots=seq(cs[0]),draw=seq(cs[2]),discard=seq(cs[1]),deck=[[ids[k-1],u] for k,u in d['partial_menus'][0]['physical']['deck']],
                belt=v[17:22],hp=v[:3],turn=v[902],corpses=w,extra_queue=v[3173:3223],card_pending=cs[3:],packet=r.packet_sha256))
            print(seed,i,g['actions'][i],f.action_gaps,r.choice_metadata['selection']['task_name'],seq(cs[0]),w['queue'],[(x['id'],x['hp']) for x in w['rows']],flush=True)
            f=step(s,f,g['actions'][i])
    campaign.write(HERE/'SOURCE.json',rows)
def positions():
    from .session import reader
    from ...ordinary_pairs.brew import session as brew
    from ...event_results.session import relics
    rows=campaign.read(HERE/'SOURCE.json')
    result=[]
    for seed in SEEDS:
        w=next(r for r in rows if r['seed']==seed)
        e,s,f=at(seed,w['index']);v=f.state.vector
        ids=e._source._backend.CARD_IDS
        exhaust=[[ids[k-1],*rest] for k,*rest in reader().exhaust(e._source._env)]
        w.update(rng=list(map(str,brew.reader().stream(e._source._env))),vitals=reader().position(e._source._env),
                 relics=relics(v),exhaust=exhaust,original_intent_damage=int(v[1001]))
        result.append(w)
    campaign.write(HERE/'POSITIONS.json',result)
if __name__=='__main__':
    expose()
    positions()
