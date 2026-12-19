from . import source
from ..registered_child_split_lifecycle import lineage as life
from ..following_combat.session import decision_pages
from ..following_combat.capture import replay,step

def run(i):
    p,case=source.record(i);job=case['source_job'];spec=job['process_rng'];core=source.roster.edition
    env=core.make_engine(process_words=spec['initial_words'],purchase_sound=spec['shop_pitch']);s=core.make_session(env);pg=decision_pages(s)
    f=s.reset(job['seed'])
    for a in case['inputs'][:-1]:f=step(s,f,a)
    for ix in range(2):
        if ix:f=step(s,f,case['inputs'][-1])
        raw=env._raw;back=pg._backing;w=life.boss.battle.r3.ordinary.observer().inspect(env._source._env)
        print(i,ix,'order',w['physical_order'],'world',w['input'],w['queue'],'marks',str(getattr(back,'_r7_native_slimes',None))[:55],str(getattr(back,'_r7_following_split',None))[:55],
              'raw',[(r[0],r[1],r[2]) for r in life.ROWS(raw.raw_base)],'public',[(r[0],r[1],r[2]) for r in life.ROWS(f.state.vector)],
              'actions',f.action_gaps,[k for k,b in enumerate(f.supported_actions) if b], 'inner',pg._source.action_gaps,
              [k for k,b in enumerate(pg._source.supported_actions) if b],'decisions',raw.hand_order.active,raw.hand_order.selected,flush=True)
if __name__=='__main__':
    for i in source.IDS:run(i)
