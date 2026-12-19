from . import source,session,candidate
from ..following_combat.capture import step
def run(i):
    _,c=source.record(i);j=c['source_job'];rng=j['process_rng']
    e=candidate.make_engine(process_words=rng['initial_words'],purchase_sound=rng['shop_pitch'])
    s=candidate.make_session(e);pages=session.decision_pages(s);seven=s;chain=[]
    while seven and not isinstance(seven,session.SevenPositions):
        chain.append(type(seven).__name__)
        seven=next((vars(seven)[k] for k in ('delegate','base','owner','_owner') if k in vars(seven)),None)
    f=s.reset(j['seed'])
    for a in c['inputs'][:-1]:f=step(s,f,a)
    env=e._source._env;raw=e._raw;idx=c['inputs'][-1]
    def current():
        inside=pages._source;w=session.view(inside,e)
        return dict(view=bool(w),seven=bool(seven),stack=[m for m in chain if 'Seven' in m or 'ime' in m],
          mark=str(session.marks(pages,e,seven,w[0]))[:220] if w else None,menu=session.menu(inside,e,w[1]) if w else None,
          paid=list(session.SKILLS),card=inside.state.vector[1253+6*idx],out=f.action_gaps,inner=inside.action_gaps,
          hold=[(x.policy_id,x.operation,x.simulator_id) for x in e._raw.bindings],legal=[k for k,b in enumerate(inside.supported_actions) if b],selection=dict(e._raw.choice_metadata['selection']))
    before=current();clone=env.clone();wire=next(b.simulator_id for b in raw.bindings if b.policy_id==idx)
    f=step(s,f,idx);after=current();source.roster.d.write(source.HERE/f'PROBE_{i}.json',dict(before=before,after=after,same=session.old.same_move(clone,wire,env)))
    print(i,before,after,flush=True)
if __name__=='__main__':run(4704)
