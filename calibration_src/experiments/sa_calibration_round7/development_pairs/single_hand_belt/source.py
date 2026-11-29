"""Locate both exact policy traces and their underlying hand-selection tasks."""
import gzip,json
from pathlib import Path
from ... import campaign
from ..following_combat.capture import replay,step,legal
from ..combined_combat_belts import edition as parent
from ...combat_edges.last_stops.choices import session as choices
from ..matching_inventory.handoff import snapshot
HERE=Path(__file__).resolve().parent
SIGN='1c5deeb2fa6bbd11649a8a28dbb123c30e324e65dd96b1f09e80361607a075e5'
def jobs():
    p=campaign.HERE/'regression'/SIGN;records=campaign.read(p/'PHYSICAL_PARTIAL_MENUS.json')['cases']
    with gzip.open(p/'games.jsonl.gz','rt') as src:
        for line in src:
            game=json.loads(line);seed=game['seed']
            if seed not in (4000064,6000029):continue
            case=next(c for c in records if c['seed']==seed);assert case['trace']==game['trace_sha256']
            yield case,game,dict(seed=seed,process_rng={k:case['job'][k] for k in ('initial_words','shop_pitch')})
def inspect():
    for case,game,j in jobs():
        n=case['partial_menus'][0]['index'];e,s,f=replay(parent,j,game['actions'][:n])
        frames=[]
        for index in (n,n+1):
            m=getattr(e,'_remaining_menu',None);raw=e._raw;v=f.state.vector;objects=choices.cards(e);snapshot0=snapshot(e,f);names=e._source._backend.CARD_IDS
            rows=[]
            for ci,pile in enumerate(objects[:4]):
                rows.append([[names[int(c[0])-1],*c] for c in pile])
            frames.append(dict(index=index,page=f.page,choices=legal(f),gaps=f.action_gaps,meta={k:v for k,v in raw.choice_metadata['selection'].items() if isinstance(v,(str,int,float,bool))},hand_positions=repr(raw.hand_order),
                  backing=type(m).__name__,objects=rows,layout=repr(getattr(m,'layout',None)),snapshot=snapshot0,indices=v[26:29],
                  keys=[k for k in vars(e) if 'remaining' in k or 'hand' in k],next=game['actions'][index]))
            f=step(s,f,game['actions'][index])
        campaign.write(HERE/f"INPUT_{j['seed']}.json",dict(job=j,prefix=game['actions'][:n],frames=frames))
        for w in frames:print(j['seed'],w['meta']['task_name'],w['indices'],w['layout'],w['objects'][0],w['snapshot']['potions'],[(b['id'],b['hp']) for b in w['snapshot']['monsters']['rows'] if b['max']],flush=True)
if __name__=='__main__':inspect()
