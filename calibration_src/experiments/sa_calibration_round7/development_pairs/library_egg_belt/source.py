"""Recover the exact pre-read RNG, real physical grid, process and seed from the retained route."""
from pathlib import Path
from ...bonfire_colorless.library import session as old
from ...event_results.session import deck,relics
from ...shop_range.audit import REL
from ..bowl_doll_followups import edition as parent
from ..bowl_doll_followups import source as old_source
from ..following_combat.capture import replay,step,legal
from ..elite_modifiers.paired_orders import POTIONS
from ..reward_cohort.original import relic_class
from ... import campaign

HERE=Path(__file__).resolve().parent
PRIOR=old_source.HERE/'NATURAL_7039.json'
def route():return campaign.read(PRIOR)
def before(runtime=parent):
    row=route();return replay(runtime,row['job'],row['actions'][:-1])
def capture():
    r=route();e,s,f=before();v=f.state.vector;raw=e._raw;env=e._source._env;names=e._source._backend.CARD_IDS
    assert r['actions'][-1]==110 and v[9]==old.EVENT['THE_LIBRARY']
    initial=old.reader().random_state(env);game=step(s,f,110);data=e._raw;w=data.raw_base
    assert game.page=='GRID_UNVERIFIED' and not any(game.supported_actions)
    exp,stop=old.expected(initial);end=old.reader().random_state(env)
    offered=[[d['card_identity']['native_id'],int(d['parameters'][1])] for d in data.choice_metadata['choices']]
    result=dict(inputs=r['actions'],job=r['job'],source=campaign.sha(PRIOR),state=parent.interface_signature().state_sha256,
        raw_before=raw.packet_sha256,raw_after=data.packet_sha256,stats=list(v[:5]),keys=list(v[12:15]),held=[[REL[k],n] for k,n in relics(v)],
        classes=[[relic_class(REL[k]),n] for k,n in relics(v)],belt=[POTIONS.get(w) for w in v[17:17+int(v[16])]],deck=[[names[c-1],u] for c,u in deck(v)],
        raw_mask=[i for i,ok in enumerate(data.backend_mask) if ok],bindings=[[b.policy_id,b.simulator_id,b.operation] for b in data.bindings],initial=initial,end=end,
        predicted=list(exp),predicted_rng=list(stop),offers=offered,physical=old.witness().describe(env),policy=legal(game))
    campaign.write(HERE/'SOURCE.json',result)
    print(result['stats'],result['belt'],initial,end, offered, result['raw_mask'],flush=True)
if __name__=='__main__':capture()
