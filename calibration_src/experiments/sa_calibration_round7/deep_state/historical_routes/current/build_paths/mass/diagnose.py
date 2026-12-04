"""Identify which independent evidence check rejects the live development sample."""
import ast,inspect
from ...first import HERE,read,write
from ...automaton.verify import at,step
from . import candidate,session
def run():
    r=read(HERE/'build_paths/moai-catalyst.json');e,s,f=at(candidate,r['seed'],r['actions'][:-1]);v=f.state.vector
    last=f;owner=e._inner.delegate;previous=owner._capture;seen=[]
    def observe(source):
        seen.append((owner._prior,source))
        return previous(source)
    owner._capture=observe
    f=step(s,f,r['actions'][-1]);before,source=seen[-1]
    if before is None:before=last
    env=e._source._env;w=session.battle.r3.ordinary.observer().inspect(env)
    args=dict(before=before,source=source,w=w,env=env,a=before.state.vector,b=source.state.vector)
    function=ast.parse(inspect.getsource(session.settled)).body[0]
    values=function.body[-1].value.values
    global LAST
    LAST=(e,s,f,before,source,w,env,owner,args)
    flags={ast.unparse(c):bool(eval(compile(ast.Expression(c),'<debug>','eval'),dict(vars(session),**args))) for c in values}
    try:st=session.copper.Stock(owner._provider,owner._delegate);err=None
    except Exception as exc:err=f'{type(exc).__name__}: {exc}'
    write(HERE/'build_paths/mass/DIAGNOSTIC.json',dict(witness=w,wrong=[k for k,on in flags.items() if not on],constructor=err,before=before.state.vector[:32],after=source.state.vector[:32],rewards=f.page))
    print('rejected',[k for k,on in flags.items() if not on],err,flush=True)
if __name__=='__main__':run()
