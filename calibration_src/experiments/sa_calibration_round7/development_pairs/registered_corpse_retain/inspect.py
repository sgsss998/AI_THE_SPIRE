from . import original
from ..registered_retired_turns import cohort,session as physical
from ..registered_death_inventory_a39 import inventory
from ..following_combat.capture import replay,step
from ..following_combat.session import decision_pages
def run(i):
    p,c=cohort.record(i);j=c['source_job'];words=j['process_rng'];module=inventory.edition
    e=module.make_engine(process_words=words['initial_words'],purchase_sound=words['shop_pitch']);s=module.make_session(e);pg=decision_pages(s);f=s.reset(j['seed']);rows=[]
    for a in c['inputs'][:-1]:f=step(s,f,a)
    env=e._source._env
    for ix in range(2):
        if ix:f=step(s,f,c['inputs'][-1])
        raw=e._raw;w=physical.family.r3.ordinary.observer().inspect(env)
        rows.append(dict(physical=w,gaps=f.action_gaps,inner=pg._source.action_gaps,state=f.state.vector[890:992],
            inner_actions=[k for k,v in enumerate(pg._source.supported_actions) if v],bindings=[(b.policy_id,b.operation,b.simulator_id) for b in raw.bindings],
            rows=physical.family.r3.ordinary.rows(f.state.vector),choice=dict(raw.choice_metadata['selection'])))
    inventory.previous.d.write(original.HERE/f'VIEW_{i}.json',dict(index=i,source=inventory.previous.d.sha(p),rows=rows))
if __name__=='__main__':
    for n in (1826,5691):run(n)
