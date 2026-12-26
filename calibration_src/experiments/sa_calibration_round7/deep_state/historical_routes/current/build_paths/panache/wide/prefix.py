"""Record where this historical 3439-field development episode diverges on the newer release."""
from . import edition
from ....first import read,write
from pathlib import Path
P=Path(__file__).resolve().parent
def run():
    rec=read(P.parent.parent/'feast-panache.json')
    e=edition.panache_parent.make_engine();s=edition.panache_parent.make_session(e);f=s.reset(rec['seed'])
    mapped=[];changes=[]
    for i,a in enumerate(rec['actions'][:1138]):
        if f.page=='REST_PROCEED' and 110<=a<117 and f.supported_actions[171] and not f.supported_actions[a]:
            changes.append(dict(index_before_old_action=i,inserted=171,page=f.page));mapped.append(171)
            f=s.step(171,frame_id=f.frame_id,action_version=f.action_version)
        mapped.append(a)
        try:g=s.step(a,frame_id=f.frame_id,action_version=f.action_version)
        except (ValueError,RuntimeError) as problem:
            v=f.state.vector
            out=dict(seed=rec['seed'],i=i,floor=v[3],hp=v[0],page=f.page,action=a,gaps=list(f.action_gaps),
                     permitted=[j for j,b in enumerate(f.supported_actions) if b],error=str(problem))
            write(P/'OLD_ROUTE.json',out);print(out,flush=True);return
        f=g
    write(P/'PUBLIC_PREFIX.json',dict(seed=rec['seed'],actions=mapped,changes=changes,old_route='feast-panache.json',floor=f.state.vector[3]));print('Reached the development branch on direct parent',changes,flush=True)
if __name__=='__main__':run()
