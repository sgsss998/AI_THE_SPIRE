from .source import *
from ...event_results.session import relics,deck
from ...shop_range.audit import REL
from ...deep_state.historical_routes.current.build_paths.panache import counter
from silent_env.observation import schema
from ..fixed_hand_bottles.session import reader
from .twins_position import command
from functools import lru_cache
from tempfile import TemporaryDirectory
from ...selection_inventory import belt
@lru_cache
def physical():
    with TemporaryDirectory() as t:return belt.build(t,HERE/'physical.cpp','_r7_three_keys_cultist_counters')
def scene(e,f):
    ids=e._source._backend.CARD_IDS;v=f.state.vector;obj=cards(e)
    faces=lambda pile:[[ids[c[0]-1],*c[1:]] for c in pile]
    fields=next(b['fields'] for b in schema()['base_blocks'] if b['name']=='player')
    state=current(e,f)
    state.update(counters=physical().read(e._source._env),hp=list(v[:3]),relics=[(REL[k],int(n)-1) for k,n in relics(v)],master=[[ids[k-1],up] for k,up in deck(v)],
        slots=faces(obj[0]),draw=faces(obj[2]),discard=faces(obj[1]),exhaust=faces(reader().exhaust(e._source._env)),
        powers={p['name'][7:]:int(v[898+j]) for j,p in enumerate(fields) if p['name'].startswith('status_') and v[898+j]},
        countdown=counter.observer().read(e._source._env,f.engine_steps),intents=[list(v[j+7:j+10]) for j in (993,1045,1097)])
    return state
def run():
    g=campaign.read(HERE/'saved-dex-51.json');e,s,f=sim.at(edition,g['seed'],g['actions'][:-1]);b=scene(e,f)
    aid=g['actions'][-1];f=sim.step(s,f,aid);a=scene(e,f)
    record=dict(seed=g['seed'],before=b,after=a,action=aid,command=command(aid))
    campaign.write(HERE/'CULTIST_EDGE.json',record)
    print('before',b['powers'],b['monsters'],b['slots'],b['resources'],b['intents'],b['relics'],flush=True)
if __name__=='__main__':run()
