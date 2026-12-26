"""Directed public routes from Neow. A floor checkpoint contains only submitted action IDs."""
import json,sys
from pathlib import Path
from time import monotonic
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...deep_state.natural import run as natural
from ...deep_state.endgame_search import conserve
from ...deep_state.natural.opening_portfolio import physical_swap
from ..act_two_registered_grids import edition
from .portfolio import HERE

def write(p,r):
    tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n');tmp.replace(p)
def run(seed,tag,prefix=(),width=115):
    tail=conserve.chooser();tactical=conserve.Search();path=HERE/f'{seed}-{tag}.json';actions=[];checkpoints=[]
    def choose(f,legal):
        a=physical_swap(f,legal)
        return a if a is not None else tail(f,legal)
    def step(s,f,a):
        out=natural.step(s,f,a);actions.append(int(a));v=out.state.vector
        if len(actions)==1 or v[3]!=f.state.vector[3] or v[12:15]!=f.state.vector[12:15]:
            checkpoints.append(dict(step=len(actions),floor=int(v[3]),act=int(v[4]),hp=int(v[0]),keys=list(v[12:15]),page=out.page))
            write(path.with_name(path.stem+'-checkpoint.json'),dict(seed=seed,actions=actions,checkpoints=checkpoints,edition=edition.__name__))
            print(seed,len(actions),int(v[3]),int(v[0]),list(v[12:15]),flush=True)
        return out
    follow=bind(natural.follow,search=lambda:tactical,step=step)
    q=follow(seed,-width,0,edition=edition,explicit_actions=list(prefix),cap=2300,opening_record={},defensive=True,boss_style=6,
             flavor=62,commit_choices=True,planned_rooms=choose)
    assert q['actions']==actions
    q.update(checkpoints=checkpoints,search_kind='directed seed search, legal public inputs, defaults for synthetic process RNG')
    write(path,q);print('RESULT',seed,q['peak'],q['reason'],q['end'],len(actions),flush=True)
    q['independent_replay']=natural.replay(q);write(path,q)
if __name__=='__main__':run(int(sys.argv[1]),sys.argv[2] if len(sys.argv)>2 else 'initial',json.loads(Path(sys.argv[3]).read_bytes())['actions'] if len(sys.argv)>3 else ())
