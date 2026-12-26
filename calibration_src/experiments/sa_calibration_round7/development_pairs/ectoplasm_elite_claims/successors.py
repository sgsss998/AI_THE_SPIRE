"""Retain concrete successor inventories separately from the three corrected claims."""
import json
from ..combined_hand_and_sear import campaign as registered
from ..following_combat.capture import replay
from ..reward_recheck.survey import observe
from ...shop_range.audit import REL
from . import edition,source
def run():
    result=[]
    for index in (5965,7039):
        job,_,_=source.source(index);_,blob=registered.worker(job,edition.__name__,2000);row=json.loads(blob)
        reference=source.campaign.read(source.HERE/f'NATURAL_{index}.json')
        assert row['trace_sha256']==reference['trace'] and row['reason']=='unsupported'
        e,s,f=replay(edition,job,row['actions']);seen=observe(e,f)
        raw=seen['raw_offers'];names=e._source._backend.CARD_IDS
        offers=[dict(kind=int(k),item=REL[int(w)] if k==2 else names[int(w)-1] if k==1 else int(w),upgrade=int(u)) for k,w,u,g,i,on in raw]
        result.append(dict(index=index,job=job,actions=row['actions'],page=f.page,scene=row['first_issue']['after']['scene'],
                           floor=int(f.state.vector[3]),held=seen['relics'],belt=seen['belt'],offers=offers,packet=e._raw.packet_sha256))
    source.campaign.write(source.HERE/'SUCCESSORS.json',result)
    for r in result:print(r['index'],r['floor'],r['held'],r['belt'],r['offers'],flush=True)
if __name__=='__main__':run()
