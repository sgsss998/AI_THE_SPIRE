from .compare import *
from ..session import fight
def run():
    with TemporaryDirectory() as tmp:
        hook=build(tmp,HERE/'entry.cpp','_r7_awakened_controlled_entry');e,s,f=prepared(candidate,35,hook.prepare);f=step(s,f,110)
        for a in (20,30):f=step(s,f,a)
        raw=e._raw;w=fight.r3.ordinary.observer().inspect(e._source._env)
        print('public',f.page,f.action_gaps,f.state.vector[4:9],fight.r3.ordinary.rows(f.state.vector)[:3]);print('witness',w)
        print('raw',[(b.policy_id,b.simulator_id) for b in raw.bindings])
        node=s
        while not isinstance(node,fight.r3.TransitionSession):node=next(vars(node)[k] for k in ('delegate','base','owner','_owner') if k in vars(node))
        src=node.pages._source;print('source',src.page,src.action_gaps,src.policy_mask==src.supported_actions,[i for i,x in enumerate(src.supported_actions) if x],fight.checked_bindings(src,raw,e._source._env,{1,2},False))
if __name__=='__main__':run()
