"""Inspect the published and physical decision at the first blocked Nightmare preview."""
from .port import DEFAULT, HERE_OUT, public
from importlib import import_module
from collections.abc import Mapping
from ...first import read, write, CARD
from .....endgame_search.tournament import at, step
from experiments.sa_calibration_round7.combat_edges.last_stops.choices import session as choice
from experiments.sa_calibration_round7.shop_range.audit import POT
from experiments.sa_calibration_round7.death_family import session as fight

def probe():
    model=import_module(DEFAULT)
    src=read(HERE_OUT/'cascade-v81.json')
    e,s,f=at(model,src['seed'],src['actions'][:-1])
    prior=public(f)
    f=step(s,f,src['actions'][-1])
    raw=e._raw
    m=e._remaining_menu
    w=fight.r3.ordinary.observer().inspect(e._source._env)
    result=dict(before=prior,blocked=public(f),task=raw.choice_metadata['selection'],
                layout=m.layout.ranks(),selection_source=m.task,belt=[POT.get(w) for w in f.state.vector[17:22]],
                hand=[(CARD[c[0]],c) for c in m.objects[0]],publication=public(e._current),physical=w,
                actions=raw.choice_metadata['choices'],raw_mask=[i for i,x in enumerate(raw.backend_mask) if x])
    print(result['selection_source'],result['belt'],result['publication']['legal'],
          w['input'],w['queue'],[c[0] for c in result['hand']],flush=True)
    def plain(value):
        if isinstance(value,Mapping):return {k:plain(v) for k,v in value.items()}
        if isinstance(value,(list,tuple)):return [plain(x) for x in value]
        return value
    write(HERE_OUT/'BLOCKED.json',plain(result))

if __name__=='__main__':probe()
