from .position import MATCH,campaign,HERE
from . import edition,audit
from ..matching_inventory.handoff import snapshot
from ..following_combat.capture import replay,step,legal
from ...death_family import session as family
def run():
    route=campaign.read(MATCH/'followup/6585.json');nat=campaign.read(HERE/'NATURAL.json');acts=nat['actions'];n=len(acts)-5
    e,s,f=replay(edition,route['job'],acts[:n]);last=[]
    for i in range(n,len(acts)+1):
        source=e._raw.raw_base;snap=snapshot(e,f);actors=snap.get('monsters',{})
        snap['spells']=[(x.get('id'),x.get('hp'),x.get('max'),x.get('powers')) for x in actors.get('rows',[])]
        snap['visible_seven']=[list(row[:10]) for row in audit.rows(f.state.vector)]
        last.append(dict(step=i,action=acts[i] if i<len(acts) else None,details=snap))
        print(i,last[-1]['action'],f.page,f.action_gaps,actors.get('physical_order'),[(x['id'],x['hp']) for x in actors.get('rows',[])],actors.get('input'),flush=True)
        if i<len(acts):f=step(s,f,acts[i])
    campaign.write(HERE/'LAST_BOUNDARY.json',last)
if __name__=='__main__':run()
