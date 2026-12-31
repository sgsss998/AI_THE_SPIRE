import gzip
import json
from . import paired,session,source,edition,core_entry

def run():
    home=source.HERE;sha=source.campaign.sha;read=source.campaign.read
    sig=edition.interface_signature();sig.assert_model_dimensions(3652,224)
    pairs=read(home/'PAIRS.json');natural=read(home/'NATURAL.json');next_fight=read(home/'NEXT_FIGHT.json')
    assert all(row['signature']==sig.state_sha256 for row in (pairs,natural,next_fight))
    assert (len(pairs['branches']),pairs['states'],pairs['accepted'],pairs['refused'])==(4,20,15,1)
    originals=[]
    for row in pairs['branches']:
        path=home/('ORIGINAL_'+row['name']+'.json');r=read(path)
        assert r['peer_sha256']==sha(home/'peer.py') and r['fixture_sources']['ShardShop.java']==sha(home/'ShardShop.java')
        assert r['position_sha256']==sha(home/'POSITION.json') and row['original']==sha(path) and r['source']==paired.RETAIL
        originals.append(sha(path))
    archive=home/natural['archive']
    assert natural['sha256']==next_fight['route']==sha(archive)
    whole=json.load(gzip.open(archive))
    assert (natural['first_new_input'],whole['engine_floor'],len(whole['actions']),whole['reason'],whole['incomplete_action_sets'])==(144,16,273,'loss',0)
    assert whole['determinism']['repeat_trace_sha256']==whole['trace_sha256']==natural['trace'] and whole['actions'][144]==118
    assert read(home/'SOURCE.json')['archive']==sha(source.ARCHIVE)
    neg=read(home/'NEGATIVE.json');assert len(neg['false_physical_receipts_rejected'])==5
    later=read(home/'NEXT_RETAIL.json')
    assert later['original']['source']==paired.RETAIL and later['original']['fixture_sources']['ShardCards.java']==sha(home/'ShardCards.java')
    assert later['position']==sha(home/'NEXT_FIGHT.json') and later['differences']=={}
    assert next_fight['first_combat']['orb_field']==1699 and next_fight['first_combat']['public']==next_fight['first_combat']['physical']==1
    known=dict(confirmed=[dict(case=493,floor=10,index=144,old_missing=118,item='PrismaticShard',price=163,gold=208,corrected=True)],
               pending_observed_shop_differences=[],pending_first_combat_reward_differences=list(later['differences']),
               measured='four retail merchant forks and the first later three-card reward from this seed')
    source.campaign.write(home/'DIFFERENCES.json',known)
    files={f.name:sha(f) for f in sorted(home.iterdir()) if f.is_file() and f.name!='FILES.json'}
    source.campaign.write(home/'FILES.json',dict(edition=edition.__name__,signature=sig.state_sha256,core=core_entry.interface_signature().state_sha256,
        parent=source.parent.interface_signature().state_sha256,core_wrap=core_entry.__name__+'.wrap',original_branches=originals,files=files))
    print(sig.state_sha256,core_entry.interface_signature().state_sha256,len(files),sha(home/'FILES.json'))
if __name__=='__main__':run()
