"""Keep only the first physical menu selected by each registered historical grid stop."""
from pathlib import Path
import gzip
import json
from ... import campaign
from ..following_combat.capture import replay,step,legal
from ..joint_discovery_replay import edition
from ..bowl_doll_followups import source as items

HERE=Path(__file__).resolve().parent
BATCH=campaign.RUNS/'development-joint-rewards-10000'

def snapshot(e,f):
    raw=e._raw;v=raw.raw_base;meta=raw.choice_metadata
    ids=e._source._backend.CARD_IDS
    def plain(value):
        if hasattr(value,'items'):return {str(k):plain(w) for k,w in value.items()}
        if isinstance(value,(tuple,list)):return [plain(x) for x in value]
        return value
    return dict(page=f.page,resources=list(v[:26]),hp=int(v[0]),floor=int(v[3]),public=legal(f),gaps=list(f.action_gaps),
        packet=raw.packet_sha256,physical=[i for i,b in enumerate(raw.backend_mask) if b],
        selection=plain(meta['selection']),choices=plain(meta['choices']),deck=[[ids[k-1],n] for k,n in items.deck(v)],
        relics=[[items.REL[k],n] for k,n in items.relics(v)],belt=[items.POTIONS.get(w) for w in v[17:17+int(v[16])]])
def run(i):
    job=campaign.read(BATCH/'manifest.json')['jobs'][i];shard=BATCH/f'shard-{i//100:04d}.jsonl.gz'
    with gzip.open(shard,'rt') as stream:r=json.loads(next(line for j,line in enumerate(stream) if j==i%100))
    assert r['page']=='GRID_UNVERIFIED' and r['reason']=='unsupported' and job['seed']==r['seed']
    a=r['actions'];e,s,f=replay(edition,job,a[:-1]);old=snapshot(e,f);f=step(s,f,a[-1]);after=snapshot(e,f)
    assert not after['public'] and after['page']==r['page']
    campaign.write(HERE/f'CASE_{i}.json',dict(job=job,source_shard=shard.name,source_sha256=campaign.sha(shard),
        source_edition=edition.interface_signature().state_sha256,trace=r['trace_sha256'],actions=a,before=old,after=after))
    print(i,old['page'],a[-1],[(c['kind_name'],c['parameters']) for c in old['choices'][:4]],after['selection']['task_name'],len(after['choices']),after['relics'],flush=True)
if __name__=='__main__':
    import sys
    for i in sys.argv[1:]:run(int(i))
