"""Recreate each registered drink with its actual carrier, underlying queue and first downstream selection."""
from pathlib import Path
import gzip,json,sys
from ..development_census import census
from ..joint_discovery_replay import edition as previous
from ..following_combat.capture import replay,step,legal
from ..joint_reward_stops.elite_prefix import snapshot
from ...selection_inventory.card_potions import session as cards
from ...selection_inventory.remaining_belt import session as final
from ... import campaign
HERE=Path(__file__).resolve().parent
CASES=(4985,5562)

def inputs(i):
    inv=campaign.read(census.HERE/'CENSUS_8600.json');f=census.FOLDER/f'shard-{i//100:04d}.jsonl.gz'
    assert inv['shards'][f.name]==campaign.sha(f)
    job=campaign.read(census.FOLDER/'manifest.json')['jobs'][i]
    with gzip.open(f,'rt') as stream:r=next(json.loads(l) for j,l in enumerate(stream) if j==i%100)
    assert r['seed']==job['seed'] and r['determinism']['matched'] and r['process_rng']['process_initial_words']==job['process_rng']['initial_words']
    return job,r,f

def snap(e,f):
    h=cards.extension();env=e._source._env;ids=e._source._backend.CARD_IDS;raw=e._raw
    seq=h.cards(env);fn=lambda q:[[ids[a-1],a,u,k,base,cost] for a,u,k,base,cost in q]
    return dict(snapshot=snapshot(e,f),page=f.page,menu=legal(f),gaps=f.action_gaps,stats=f.state.vector[898:914],pending=f.state.vector[3173:3223],
        kernel_card=h.queue(env),kernel_swift=final.extension().queue(env),kernel_queue=final.Kernel.queue(env),tags=getattr(e,'_hand_potion_tags',None),
        rng=h.rng(env),task=json.loads(json.dumps(raw.choice_metadata['selection'],default=dict)),hand=fn(seq[0]),discard=fn(seq[1]),draw=fn(seq[2]),
        shown=[(d['slot'],d['parameters'][:2],d.get('card_identity',{}).get('native_id')) for d in raw.choice_metadata['choices'] if d['legal']],
        paid_fields={n:repr(getattr(e,n))[:90] for n in vars(e) if ('belt' in n or 'drink' in n) and not n.startswith('_hand_belt_card_controls')},
        steps=f.engine_steps)

def verify_registered(i):
    """Revalidate the archived failing frames without executing the historical boundary write."""
    job,r,file=inputs(i);point=r['first_semantic'];doc=campaign.read(HERE/f'SOURCE_{i}.json')
    assert doc['archive']==campaign.sha(file) and doc['job']==job and doc['old']==point['findings']
    assert doc['original_trace']==r['trace_sha256'] and doc['natural_actions']==r['actions']
    for phase,j in [('before',point['step']),('after',point['step']+1)]:
        vals=dict(point[phase]['state_nonzero']);snap=next(x for x in doc['samples'] if x['before_action']==j)
        assert [vals.get(k,0) for k in range(3173,3223)]==snap['pending']
        assert snap['menu']==point[phase]['legal'] and snap['steps']==point[phase]['engine_steps']
    return doc

if __name__=='__main__':
    for i in CASES:verify_registered(i)
