"""Enter the actual City treasure and compare independent legal continuations."""
from .run import HERE,read,write,follow,replay
from ..bronze_boss import city_v27 as candidate
from ..gremlin_leader.verify import at,step
from ...episode import option_row,snapshot
from itertools import product


def seed_path(source,pattern):
    line=source['actions'][:490];e,s,f=at(candidate,source['seed'],line)
    def go(a):
        nonlocal f
        f=step(s,f,a);line.append(a)
    go(110)
    for kind in (4,2):
        opts=[a for a,b in enumerate(f.supported_actions) if b and (r:=option_row(f.state.vector,a)) and r[0]==kind]
        if opts:go(opts[0])
    if f.state.vector[6]==2:go(171)
    if pattern=='old':go(110)
    else:
        go(111);go(111 if 'skip' in pattern else 110)
        for _ in range(8):
            if f.state.vector[6]!=1:break
            legal=[a for a,b in enumerate(f.supported_actions) if b and 110<=a<170]
            if not legal:break
            go(legal[0])
        if f.state.vector[6]==5:go(111 if pattern.endswith('fight') else 110)
    return line,snapshot(f)

def run():
    source=read(HERE.parent/'gremlin_summons/bird-floor31.json');home=HERE/'chest_paths';home.mkdir(exist_ok=True)
    rows=[]
    for width in [76,120,192]:
        for pattern in ('old','skip-fight','accept-fight','skip-elite','accept-elite'):
            line,start=seed_path(source,pattern)
            q=follow(source['seed'],-width,0,flavor=34,edition=candidate,explicit_actions=line,defensive=True,commit_choices=True)
            row=dict(pattern=pattern,width=width,start=start['scene'],peak=q['peak'],end=q['end']['scene'],reason=q['reason'],hp=q['end']['hp'],steps=len(q['actions']))
            rows.append(row);write(home/'RESULT.json',rows);q['independent_replay']=replay(q);write(home/f'{pattern}-{width}.json',q)
            print(row,flush=True)
            if q['peak']>33:return
if __name__=='__main__':run()
