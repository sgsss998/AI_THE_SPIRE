import gzip,json
from . import source,edition,geometry
from ..calibrated_worker import build
from ... import campaign

def run():
    case=source.paid.case(source.INDEX)
    i,encoded=build(geometry)(case['job'],edition.__name__,2000)
    data=json.loads(encoded);old=case['actions']
    assert i==source.INDEX and data['determinism']['matched']
    assert data['actions'][:len(old)]==old and len(data['actions'])>len(old)
    raw=source.HERE/'ROUTE.json.gz'
    raw.write_bytes(gzip.compress(encoded.encode(),mtime=0))
    summary=dict(index=i,signature=edition.interface_signature().state_sha256,old_stop=len(old),
                 reason=data['reason'],floor=data['engine_floor'],decisions=len(data['actions']),
                 missed_menus=data['incomplete_action_sets'],semantic_counts=data['semantic_counts'],
                 first_partial=data['first_partial'],cause=data['cause'],trace=campaign.sha(raw))
    campaign.write(source.HERE/'NATURAL.json',summary)
    print(i,summary['old_stop'],summary['reason'],summary['floor'],summary['decisions'],summary['missed_menus'],flush=True)
if __name__=='__main__':run()
