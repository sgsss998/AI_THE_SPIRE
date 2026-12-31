from pathlib import Path
import gzip,json
from . import capture,edition

def run():
    d=capture.HERE;sig=edition.interface_signature().state_sha256
    names=set('capture.py belt.py core_entry.py edition.py panache_entry.py process_entry.py map_entry.py from_start.py fish_original.py fish_peer.py paired.py natural.py negative.py seal.py REPORT.md NEGATIVE.json'.split())
    assert len(capture.campaign.read(d/'NEGATIVE.json')['rejected'])==10
    for i in (3494,3839):
        case=capture.campaign.read(d/f'CASE_{i}.json')
        paired=capture.campaign.read(d/f'PAIRED_{i}.json')
        sample=d/f'FISH_MAPPED_{i}.json'
        assert paired['source']==capture.campaign.sha(sample) and paired['signature']==sig
        path=d/f'route-{i}.json.gz'
        result=json.loads(gzip.decompress(path.read_bytes()))
        assert result['reason']=='loss' and result['incomplete_action_sets']==0 and result['determinism']['matched']
        assert result['actions'][:len(case['actions'])]==case['actions']
        names.update([f'CASE_{i}.json',sample.name,path.name,f'PAIRED_{i}.json'])
        prefix=d/str(i)
        native=capture.campaign.read(prefix/'ELITE_NATURAL.json')
        assert native['status']=='unbound_original_control' and native['seed']==case['job']['seed']
        names.update(str(Path(str(i))/n) for n in ['PLAN.json','ELITE_NATURAL.json',*native['files']])
    capture.campaign.write(d/'FILES.json',dict(signature=sig,files={n:capture.campaign.sha(d/n) for n in sorted(names)}))
    print(capture.campaign.sha(d/'FILES.json'),len(names),flush=True)
if __name__=='__main__':run()
