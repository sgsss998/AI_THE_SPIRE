"""Record the physical model action prefix before the floor-six elite reward, for a fresh original replay."""
from ..bowl_doll_followups.paired import native_relic
from ..library_egg_belt import edition
from .source import HERE,campaign,source,replay,step,legal,deck,POTIONS,relics

def snapshot(e,f):
    v=f.state.vector;ids=e._source._backend.CARD_IDS
    return dict(floor=int(v[3]),hp=int(v[0]),max_hp=int(v[1]),gold=int(v[2]),global_screen=int(v[6]),battle=bool(v[7]),
        page=f.page,actions=legal(f),keys=list(map(bool,v[12:15])),deck=[[ids[int(k)-1],int(up)] for k,up in deck(v)],
        belt=[POTIONS.get(v[17+i],'Potion Slot') for i in range(int(v[16]))],
        held=[native_relic(int(k)) for k,n in relics(v)])
def run():
    job,r,_=source(1026);e,s,f=replay(edition,job,[])
    data=[]
    for action in r['actions']:
        before=snapshot(e,f);f=step(s,f,action)
        data.append(dict(before=before,action=action,after=snapshot(e,f)))
    campaign.write(HERE/'ELITE_PREFIX.json',dict(seed=job['seed'],job=job,rows=data))
    print([(z['before']['page'],z['before']['global_screen'],z['action']) for z in data],flush=True)
if __name__=='__main__':run()
