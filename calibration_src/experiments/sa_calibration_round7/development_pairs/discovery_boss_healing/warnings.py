import gzip,json
from . import edition
from .sources import HERE,cases,campaign
from ..following_combat.capture import replay,step,legal
from ...shop_range.audit import POT
def run():
    case=next(c for c in cases() if c['index']==4939)
    row=json.load(gzip.open(HERE/'route-4939.json.gz'));e,s,f=replay(edition,case['job'],[])
    out=[]
    for i,a in enumerate(row['actions'],1):
        f=step(s,f,a)
        if f.action_gaps:
            v=f.state.vector;meta=e._raw.choice_metadata['selection']
            out.append(dict(step=i,action=a,floor=v[3],health=v[0],page=f.page,selection=meta['task_name'],
                     belt=[POT.get(v[k]) for k in range(17,17+int(v[16]))],actions=legal(f),gaps=f.action_gaps))
    assert len(out)==row['incomplete_action_sets']
    campaign.write(HERE/'DOWNSTREAM_WARNINGS.json',dict(index=4939,rows=out))
if __name__=='__main__':run()
