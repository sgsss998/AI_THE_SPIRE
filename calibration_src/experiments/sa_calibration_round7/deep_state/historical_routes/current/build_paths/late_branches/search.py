"""Develop the three-key boss line using cloned combat turns, accepting only independently replayed inputs."""
from argparse import ArgumentParser
from hashlib import sha256
from time import monotonic
from . import candidate
from .port import HERE_OUT,public
from ..segments import compiler,metrics
from ...first import read,write
from .....endgame_search import tournament as sim
from .....natural.run import fingerprint

def plan(solver,env,width,keep,styles,salt,on_stage=None,victory_budget=1):
    active=[(solver.initial(env),[])]
    best=None;best_moves=[];stages=[];victories={}
    for epoch in range(14):
        states={}
        for index,(branch,prior) in enumerate(active):
            for j in range(styles):
                style=(62*epoch+41*index+29*j+17*salt)%419
                for row in solver.stage(branch,2,width,style,6):
                    moves=prior+row.pop('moves')
                    if row['outcome']==1:
                        value=(row['life']+27*row['fairy'],row['life'])
                        victories.setdefault(row['key'],(value,moves))
                        if len(victories)>=victory_budget:
                            value,chosen=max(victories.values(),key=lambda item:item[0])
                            return chosen,dict(win=True,life=value[1],effective_life=value[0],
                                  distinct_victories=len(victories),stages=stages)
                        continue
                    if row['outcome']==2:
                        rank=(row['phase'],-row['boss'],row['turn'])
                        if best is None or rank>best:
                            best,best_moves=rank,moves
                    elif row['key'] not in states:
                        states[row['key']]=row,moves
        stages.append(len(states))
        if on_stage:
            on_stage(stages,best)
        if not states:break
        axes=[sorted(states.values(),key=lambda pair:metrics(pair[0])[i],reverse=True) for i in range(6)]
        picked={}
        for line in zip(*axes):
            for row,moves in line:
                picked.setdefault(row['key'],(row['copy'],moves))
                if len(picked)==keep:break
            if len(picked)==keep:break
        active=list(picked.values())
    if victories:
        value,chosen=max(victories.values(),key=lambda item:item[0])
        return chosen,dict(win=True,life=value[1],effective_life=value[0],distinct_victories=len(victories),stages=stages)
    return best_moves,dict(win=False,best_loss=best,stages=stages)

def run(source,name,cut,first,width,keep,styles,salt):
    src=read(HERE_OUT/source);start=monotonic()
    actions=src['actions'][:cut]
    e,s,f=sim.at(candidate,src['seed'],actions)
    def submit(action):
        nonlocal f
        if not f.supported_actions[action]:raise AssertionError((action,public(f)))
        actions.append(action);f=sim.step(s,f,action)
    for action in first:submit(action)
    target_floor=int(f.state.vector[3])
    solver=compiler();attempts=[];last_problem=None
    for cycle in range(10):
        if f.done or int(f.state.vector[3])!=target_floor or not f.state.vector[7] or not any(f.supported_actions):break
        def report_stage(stages,best):
            write(HERE_OUT/(name+'-stages.json'),dict(cycle=cycle,stages=stages,best_loss=best,
                  public_steps=len(actions),elapsed=round(monotonic()-start,2)))
        seq,model=plan(solver,e._source._env,width,keep,styles,salt+cycle*7,report_stage)
        before=len(actions);problem=None
        for key,raws in seq:
            if f.done or int(f.state.vector[3])!=target_floor or not f.state.vector[7]:break
            if solver.key(e._source._env)!=key:
                problem='Hand order or physical state changed after the public actions'
                break
            for raw in raws:
                found=[a for a in sim.playable(e,s,raw) if a is not None and f.supported_actions[a]]
                if found:
                    submit(found[0]);continue
                if f.page=='R7_COMBAT_SINGLE_HAND' and 81<=raw<91:
                    slot=raw-81;rank=int(f.state.vector[2684+slot])
                    if rank>0 and f.supported_actions[109+rank]:
                        submit(109+rank)
                        if f.supported_actions[172]:
                            submit(172);continue
                problem=dict(raw=raw,public=public(f));break
            if problem:break
        attempts.append(dict(cycle=cycle,computed=model,public_actions=len(actions)-before,
                             public=public(f),divergence=problem))
        write(HERE_OUT/(name+'-progress.json'),attempts)
        if len(actions)==before and last_problem==problem:break
        last_problem=problem
        if not seq:break
    ee,ss,again=sim.at(candidate,src['seed'],[])
    digest=sha256()
    for action in actions:
        assert again.supported_actions[action]
        digest.update(fingerprint(again));again=sim.step(ss,again,action)
    assert (again.state.vector,again.supported_actions,again.done)==(f.state.vector,f.supported_actions,f.done)
    result=dict(source=source,ordinary_start=True,development_backtracking=True,seed=src['seed'],
        edition=candidate.__name__,signature=candidate.interface_signature().metadata(),
        cut=cut,first=first,width=width,keep=keep,styles=styles,salt=salt,actions=actions,trace=digest.hexdigest(),
        independent_replay=True,end=public(f),attempts=attempts,seconds=round(monotonic()-start,2))
    write(HERE_OUT/(name+'.json'),result)
    print(name,len(actions),public(f),flush=True)

if __name__=='__main__':
    arg=ArgumentParser()
    arg.add_argument('source');arg.add_argument('name');arg.add_argument('--cut',type=int)
    arg.add_argument('--first',type=int,nargs='*',default=[])
    arg.add_argument('--width',type=int,default=180);arg.add_argument('--keep',type=int,default=22)
    arg.add_argument('--styles',type=int,default=3);arg.add_argument('--salt',type=int,default=7)
    q=arg.parse_args();run(q.source,q.name,q.cut,q.first,q.width,q.keep,q.styles,q.salt)
