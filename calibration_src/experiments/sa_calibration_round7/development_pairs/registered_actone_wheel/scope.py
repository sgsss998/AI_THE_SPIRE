"""Reject other acts, unrelated events, and held bottles without erasing upstream evidence."""
from dataclasses import replace
from . import source,edition,session

def run():
    i=3064;doc=source.campaign.read(source.HERE/'SOURCE_3064.json');job,actions,_=source.job_trace(i)
    e,s,f=source.replay(source.prior,job,actions[:doc['start']['after']])
    assert session.present(f,e)==0;rejected=[]
    for name,pos,val in [('another act',4,2),('wrong event',9,1),('wrong room',8,4),('potions present',17,28),('not A20',5,19),('malformed row',322,1)]:
        v=list(f.state.vector);v[pos]=val;mutant=replace(f,state=replace(f.state,vector=tuple(v)))
        assert session.present(mutant,e)==-1;rejected.append(name)
    assert session.present(replace(f,engine_steps=f.engine_steps-1),e)==-1;rejected.append('stale physical packet')
    source.campaign.write(source.HERE/'SCOPE.json',dict(signature=edition.interface_signature().state_sha256,untested_belt_rejected=True,cases=rejected))
if __name__=='__main__':run()
