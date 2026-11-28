"""Try a health-preserving lookahead from a fully replayed City route at earlier decision points."""
from pathlib import Path
from .run import HERE,read,write,follow,replay
from ..discovery_card import candidate
from ..gremlin_leader.verify import step
def run():
    path=HERE.parent/'gremlin_summons/bird-floor31.json';r=read(path);seed=r['seed'];line=r['actions']
    e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(seed,ascension=20,final_act=True);starts={}
    for i,a in enumerate(line):
        fl=int(f.state.vector[3])
        if fl in (26,27,28,29,30,31):starts.setdefault(fl,i)
        f=step(s,f,a)
    folder=HERE/'strong_beam';folder.mkdir(exist_ok=True);done=[]
    for floor in (31,30,29,28,26,27):
        for width in (96,160):
            q=follow(seed,-width,0,flavor=34,edition=candidate,explicit_actions=line[:starts[floor]],defensive=True,commit_choices=True)
            q['independent_replay']=replay(q);write(folder/(f'from{floor}-w{width}.json'),q)
            row=dict(from_floor=floor,width=width,peak=q['peak'],remaining_hp=q['end']['hp'],reason=q['reason'],scene=q['end']['scene'],steps=len(q['actions']),seconds=q['seconds'])
            done.append(row);write(folder/'RESULT.json',done);print(row,flush=True)
            if q['peak']>=35:return
if __name__=='__main__':run()
