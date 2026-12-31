"""Isolate two card countdowns in the same actual development decision, then play the same card."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from experiments.sa_calibration_round7.death_family.thief_rewards.observation.build import build
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ...automaton.verify import at,step
from ...first import CARD,read,write
from . import candidate,counter

P=Path(__file__).resolve().parent
def digest(v):
    return sha256(json.dumps(v,separators=(',',':')).encode()).hexdigest()
def run():
    rec=read(P.parent/'feast-panache.json')
    entry=next(x['step']+1 for x in read(P.parent/'feast-jaws.json')['milestones'] if x['floor']==47 and x['screen']==5)
    e,s,f=at(candidate,rec['seed'],rec['actions'][:entry]);trial=None
    for i,a in enumerate(rec['actions'][entry:],entry):
        v=f.state.vector
        if f.page=='DELEGATED' and v[974] and e._raw.choice_metadata['selection']['input_state']==1 and sum(v[994+52*i]>v[974] for i in range(3))>=2:
            for j in range(10):
                name=CARD.get(int(v[1253+6*j]))
                if name in ('CALTROPS','ACCURACY','WELL_LAID_PLANS','WRAITH_FORM','BANDAGE_UP','DEFLECT') and f.supported_actions[j]:
                    trial=(i,j,name);break
        if trial is not None:break
        f=step(s,f,a)
    if trial is None:raise AssertionError('No natural decision with two survivors and a non-damaging playable card')
    cut,act,card=trial
    original_counter=counter.remaining(e,f)
    results=[]
    with TemporaryDirectory() as tmp:
        ctl=build(tmp,P/'controlled_pair.cpp','_r7_panache_controlled_pair')
        for value in (1,2):
            ee,ss,ff=at(candidate,rec['seed'],rec['actions'][:cut-1])
            backend=ee._source
            capture=backend._capture
            def controlled_capture():
                ctl.set_count(backend._env,backend._env.steps,value)
                return capture()
            backend._capture=controlled_capture
            try:ff=step(ss,ff,rec['actions'][cut-1])
            finally:del backend._capture
            view=ff.state.vector
            before=counter.remaining(ee,ff)
            assert before==value and ff.supported_actions[act]
            after=step(ss,ff,act)
            w=after.state.vector
            results.append(dict(setup_counter=value,public_S=digest(view),public_A=digest(ff.supported_actions),
                          strength=int(view[974]),counter_before=before,counter_after=counter.remaining(ee,after),
                          entities_before=[list(view[j:j+4]) for j in (993,1045,1097)],
                          entities_after=[list(w[j:j+4]) for j in (993,1045,1097)],after_S=digest(w)))
    first,second=results
    assert first['public_S']==second['public_S'] and first['public_A']==second['public_A']
    assert first['counter_after']==5 and second['counter_after']==1 and first['entities_before']==second['entities_before']
    assert second['entities_after']==second['entities_before']
    assert all((a[1],a[3])==(max(0,b[1]-max(first['strength']-b[3],0)),max(0,b[3]-first['strength']))
               for a,b in zip(first['entities_after'],second['entities_after'],strict=True))
    methods=dump(('powers.PanachePower',))['powers.PanachePower'];method=next(lines for name,lines in methods.items() if name.startswith('onUseCard'))
    assert any('ICONST_5' in z for z in method) and any('DamageAllEnemiesAction' in z for z in method)
    write(P/'COLLISION.json',dict(seed=rec['seed'],natural_prefix=cut,edition=candidate.interface_signature().metadata(),
           old_width=len(f.state.vector),natural_remaining=original_counter,shared_non_damaging_public_action=act,card=card,
           original_jar=RETAIL,original_on_use_sha256=digest(method),original_on_use=method,controlled_pair=results,
           precondition='Two isolated clones of the same naturally reached F48 decision; only counter changed before the public observation.'))
    print('Panache collision',cut,act,card,[(r['counter_before'],r['counter_after'],r['entities_after']) for r in results])
if __name__=='__main__':run()
