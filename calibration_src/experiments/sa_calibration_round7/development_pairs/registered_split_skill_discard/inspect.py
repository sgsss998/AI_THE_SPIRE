from . import source
from ..following_combat.session import decision_pages
from ..following_combat.capture import replay,step
from ..registered_split_discard import session as old
def run(i):
    p,c=source.record(i);j=c['source_job'];words=j['process_rng'];module=source.inventory.edition
    e=module.make_engine(process_words=words['initial_words'],purchase_sound=words['shop_pitch']);s=module.make_session(e);pg=decision_pages(s);f=s.reset(j['seed']);rows=[]
    for a in c['inputs'][:-1]:f=step(s,f,a)
    env=e._source._env
    for ix in range(2):
        if ix:f=step(s,f,c['inputs'][-1])
        raw=e._raw;w=old.battle.r3.ordinary.observer().inspect(env)
        marks={k:str(getattr(b,k,None)) for b,k in ((e,'_r7_native_slimes'),(e,'_r7_following_split'),(pg,'_split_boss_row'))}
        rows.append(dict(marks=marks,physical=w,raw=old.life.ROWS(raw.raw_base),public=old.life.ROWS(f.state.vector),gaps=f.action_gaps,
            inner=pg._source.action_gaps,physical_actions=[x.policy_id for x in raw.bindings],inner_actions=[k for k,b in enumerate(pg._source.supported_actions) if b],choice=dict(raw.choice_metadata['selection'])))
    source.roster.d.write(source.HERE/f'VIEW_{i}.json',dict(index=i,rows=rows))
    print(i,[(r['gaps'],r['physical']['physical_order'],r['choice']['task_name'],{k:v[:32] for k,v in r['marks'].items()}) for r in rows],flush=True)
if __name__=='__main__':
    for n in source.IDS:run(n)
