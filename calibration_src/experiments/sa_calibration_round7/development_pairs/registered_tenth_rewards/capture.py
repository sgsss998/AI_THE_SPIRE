import gzip,json
from pathlib import Path
from ..registered_bowl_following import edition
from ..registered_bowl_following import capture as prior
from ..registered_looter_bowl import capture as theft
from ..following_combat.capture import replay,step
from ..reward_recheck.survey import observe
from ...development_rewards.encounters.session import enemy_receipt

HERE=Path(__file__).resolve().parent
io=prior.campaign
def run():
    arc=prior.HERE/'ROUTE_1096.json.gz'
    route=json.load(gzip.open(arc,'rt'));job=io.read(prior.HERE/'CASE_1096.json')['job']
    assert route['determinism']['matched'] and len(route['actions'])==412
    e,s,f=replay(edition,job,route['actions'][:-1]);v=e._raw.raw_base
    prior_view=observe(e,f);owner=e._inner.delegate
    from ...death_family import session as combat
    slots=combat.r3.ordinary.observer().inspect(e._source._env)
    watch=owner._pickup_purses
    streams=theft.rng(e)
    a=route['actions'][-1];f=step(s,f,a);w=e._raw.raw_base;names=e._source._backend.CARD_IDS
    rec=dict(job=job,archive=io.sha(arc),parent=edition.interface_signature().state_sha256,step=len(route['actions']),last=a,
        prefix=route['actions'],stats=list(w[:26]),before=prior_view,after=observe(e,f),words=streams,post=theft.rng(e),
        purse_source=watch,before_actors=slots,after_actors=enemy_receipt(e._source._env,f.engine_steps),
        deck=[[names[k-1],u] for k,u in theft.deck(w)],held=[[theft.relic_class(theft.REL[k]),n] for k,n in theft.relics(w)],
        belt=[theft.POTIONS.get(v) for v in w[17:17+int(w[16])]],items=[(c['kind_name'],c['parameters'],c['legal']) for c in e._raw.choice_metadata['choices']],
        raw_rows=[list(w[x:x+6]) for x in range(322,706,6) if w[x]],prior_stats=list(v[:26]))
    io.write(HERE/'CASE.json',rec)
    print(f.page,rec['held'],rec['belt'],rec['items'],rec['before_actors'],flush=True)

if __name__=='__main__':run()
