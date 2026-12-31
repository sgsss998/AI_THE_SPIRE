"""Re-run the same 89 inputs and compare all three actual potion trajectories with the trainable interface."""
import gzip
import json
from .compare import HERE,edition,campaign,development_start
from ..following_combat.capture import step
from ..elite_modifiers.paired_orders import POTIONS
from ...death_family import session as fight

def observed(e,f,original):
    v=f.state.vector
    field=original['raw']['game_state']
    actual=field['combat_state']
    rows=fight.r3.ordinary.rows(v)
    belt=[POTIONS[int(b)] if b else 'Potion Slot' for b in v[17:17+int(v[16])]]
    compact=lambda m,k:{x['id']:x['amount'] for x in m['powers']}.get(k,0)
    against=dict(hp=field['current_hp'],gold=field['gold'],floor=field['floor'],belt=[p['id'] for p in field['potions']],
        actors=[[m['id'],m['current_hp'],m['block'],compact(m,'Artifact'),compact(m,'Poison')] for m in actual['monsters']])
    model=dict(hp=v[0],gold=v[2],floor=v[3],belt=belt,
        actors=[[('Sentry' if r[0]==fight.MONSTERS['SENTRY']+1 else 'different'),int(r[1]),int(r[3]),
            int(r[fight.STATUS['ARTIFACT']]),int(r[fight.STATUS['POISON']])] for r in rows[:3]])
    return dict(model=model,original=against,matched=model==against,action_gaps=f.action_gaps)

def run(after_pick=False):
    source=development_start.HERE/'development/random10/recording'
    old=campaign.read(source/'COMPARISON.json')
    results=[]
    for index in range(3):
        suffix=f'{index}-selected' if after_pick else str(index)
        proof=campaign.read(HERE/f'POISON_{suffix}.json')
        count=proof['prefix']
        assert count==(90 if after_pick else 89)
        rows=[json.loads(l) for l in gzip.decompress((HERE/proof['archive']).read_bytes()).splitlines()]
        e=edition.make_engine(original_sources=[])
        session=edition.make_session(e);f=session.reset(proof['seed'])
        for row in old['rows'][:count]:
            if row['status']=='presentation_ack' and row['public_action'] is None:continue
            assert row['status']=='executed'
            f=step(session,f,row['public_action'])
        frames=[observed(e,f,rows[count]['before'])]
        assert frames[0]['matched']
        operations=[]
        for row in rows[count:92]:
            action=row['aid']
            offered=[i for i,x in enumerate(f.supported_actions) if x]
            operations.append(dict(original=row['command'],action=action,offered=offered))
            if action not in offered:break
            f=step(session,f,action);frames.append(observed(e,f,row['after']))
        results.append(dict(target=index,operations=operations,frames=frames,matched=len(frames)==93-count and all(x['matched'] for x in frames)))
    filename='SELECTED_RESULTS.json' if after_pick else 'TARGET_RESULTS.json'
    campaign.write(HERE/filename,dict(edition=edition.interface_signature().state_sha256,branches=results))
    print([(r['target'],r['matched'],len(r['frames'])) for r in results],flush=True)
if __name__=='__main__':
    import sys
    run(sys.argv[1:]==['selected'])
