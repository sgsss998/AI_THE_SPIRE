import json,gzip
from pathlib import Path
from ..registered_boss_relic_offers import edition,source as parent
from ..registered_looter_bowl import capture as theft
from ..following_combat.capture import replay,step
from ...development_rewards.encounters.session import enemy_receipt
from ...death_family import session as combat

HERE=Path(__file__).resolve().parent
io=parent.campaign

def relic_class(wire):
    key=theft.REL[wire]
    return 'SneckoSkull' if key=='SNECKO_SKULL' else theft.relic_class(key)


def run():
    path=parent.HERE/'ROUTE_3515.json.gz';r=json.load(gzip.open(path,'rt'));job=parent.record(3515)['job']
    assert r['determinism']['matched'] and len(r['actions'])==432
    e,s,b=replay(edition,job,r['actions'][:-1]);initial=theft.rng(e);prior=combat.r3.ordinary.observer().inspect(e._source._env)
    f=step(s,b,r['actions'][-1]);v=e._raw.raw_base
    evidence=dict(job=job,prefix=r['actions'],parent=edition.interface_signature().state_sha256,trace=io.sha(path),
        original_frontier=io.sha(parent.HERE/'NEXT_3515.json'),words=initial,post=theft.rng(e),
        source_actors=prior['rows'],end_actors=enemy_receipt(e._source._env,f.engine_steps),page=f.page,gaps=f.action_gaps,
        held=[[relic_class(k),n] for k,n in theft.relics(v)],stats=list(v[:26]),
        deck=[[e._source._backend.CARD_IDS[k-1],u] for k,u in theft.deck(v)],belt=[theft.POTIONS.get(n) for n in v[17:17+int(v[16])]],
        offers=[(z['kind_name'],z['parameters'],z['legal'],(z.get('card_identity') or {}).get('native_id')) for z in e._raw.choice_metadata['choices']],
        physical_potions=[theft.POTIONS[int(z['parameters'][0])] for z in e._raw.choice_metadata['choices'] if z['kind_name']=='POTION'])
    io.write(HERE/'CASE.json',evidence);print(evidence['end_actors'],evidence['held'],evidence['physical_potions'],flush=True)

if __name__=='__main__':run()
