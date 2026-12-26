from .original import HERE,RECORD
from experiments.sa_calibration_round6.reference import read,write,sha
from .. import library_and_designer as baseline
from ..grids.verify import step
from ..selection_inventory.card_potions.session import extension
from ..shop_range.audit import POT,REL
from ..bonfire_colorless.verify import keys
from pathlib import Path
def prefix():
    if (HERE/'INPUT.json').exists():return read(HERE/'INPUT.json')
    d=read(RECORD/'COMPARISON.json')
    actions=[row['public_action'] for row in d['rows'][:138]];assert all(isinstance(i,int) for i in actions)
    return dict(seed=d['seed'],actions=actions,source_sha256=sha(RECORD/'ACTIONS.jsonl'),comparator_sha256=sha(RECORD/'COMPARISON.json'))
def at(m=baseline):
    data=prefix();e=m.make_engine();s=m.make_session(e);f=s.reset(data['seed']%(1<<64));before=None
    for a in data['actions']:
        before=f;f=step(s,f,a)
    return e,s,before,f
def inspect():
    q=prefix();write(HERE/'INPUT.json',q);e,s,b,f=at();r=e._raw
    d=dict(before=dict(actions=keys(b),belt=b.state.vector[17:22]),after=dict(page=f.page,actions=keys(f),gaps=f.action_gaps,internal=keys(e._current),internal_gaps=e._current.action_gaps,view=f.state.vector[:32],bindings=[(q.policy_id,q.simulator_id,q.operation) for q in r.bindings],raw=[i for i,on in enumerate(r.backend_mask) if on],meta=dict(r.choice_metadata['selection']),choices=[(row['slot'],row['kind_name'],row['sim_action'],row['card_identity']['native_id'] if row['kind_name']=='CARD' else '') for row in r.choice_metadata['choices']],belt=[POT.get(w) for w in f.state.vector[17:22]],relics=[REL.get(w) for w in f.state.vector[32:112:2] if w],
        rng=extension().rng(e._source._env),piles=extension().cards(e._source._env)))
    write(HERE/'BASELINE.json',d);print(d['after']['choices'],d['after']['gaps'],d['after']['internal_gaps'])
if __name__=='__main__':inspect()
