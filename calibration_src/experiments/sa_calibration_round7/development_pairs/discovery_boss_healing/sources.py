import json
from pathlib import Path
from ... import campaign
from ..discovery_after_casualty.inspect_cases import HERE as ARCHIVE
from ..joint_discovery_replay import edition
from ..following_combat.capture import replay,step,legal
from ...death_family import session as fight
from ...selection_inventory.card_potions import session as potion
HERE=Path(__file__).resolve().parent
INDICES=(1008,4939)
def cases():return [c for c in campaign.read(ARCHIVE/'CURRENT.json')['cases'] if c['index'] in INDICES]
def run():
    initial={r['index']:r for r in campaign.read(ARCHIVE/'ORIGINS.json')['cases'] if r['index'] in INDICES}
    findings=[]
    for c in cases():
        e,s,f=replay(edition,c['job'],c['prefix'][:-4]);start=[]
        for a in c['prefix'][-4:]:
            v=f.state.vector;lower=e._raw;probe=fight.r3.ordinary.observer().inspect(e._source._env)
            hand=potion.extension().cards(e._source._env)[0];names=e._source._backend.CARD_IDS
            start.append(dict(action=a,hp=v[0],hand=[names[int(x[0])-1] for x in hand],actors=probe['rows'],queue=probe['queue'],frame=f.page))
            f=step(s,f,a)
        raw=e._raw;env=e._source._env;kv=potion.extension()
        options=[]
        for item in raw.bindings:
            trial=env.clone();before=kv.cards(trial);assert trial.step(item.simulator_id)
            options.append(dict(action=item.policy_id,lower=item.simulator_id,health=float(trial.observe()[0]),hand=kv.cards(trial)[0],original_hand=before[0],state=fight.r3.ordinary.observer().inspect(trial)))
        findings.append(dict(index=c['index'],source=c['source'],prior_inputs=c['prefix'],job=c['job'],origin=initial[c['index']],start=start,menu=legal(f),open=f.action_gaps,end=c['after']['rows'],branches=options))
        print(c['index'],[(x['action'],x['hand'],x['queue']) for x in start[-2:]],flush=True)
    campaign.write(HERE/'SOURCE.json',dict(parent=edition.interface_signature().state_sha256,parents={s:campaign.sha(ARCHIVE/s) for s in ('CURRENT.json','ORIGINS.json')},cases=findings))
def view(e,f):
    env=e._source._env;w=fight.r3.ordinary.observer().inspect(env);k=potion.extension()
    return dict(hp=int(f.state.vector[0]),resources=list(f.state.vector[:26]),page=f.page,actions=legal(f),gaps=list(f.action_gaps),
                actors=[(r['id'],r['hp'],r['powers']) for r in w['rows']],queue=w['queue'],lower_order=w['physical_order'],
                visible=[list(f.state.vector[b:b+52]) for b in range(993,1253,52) if f.state.vector[b]],cards=k.cards(env))

if __name__=='__main__':run()
