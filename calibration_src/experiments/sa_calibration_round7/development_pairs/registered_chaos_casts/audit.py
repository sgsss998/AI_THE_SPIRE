import gzip,json
from . import capture,receipts
from ... import campaign

def run(number):
    h=capture.HERE
    model=campaign.read(h/f'MODEL_{number}.json')
    p=h.parent/'registered_emerald_comparison/originals'/f'{number:02}.json.gz'
    previous=json.loads(gzip.decompress(p.read_bytes()));result=receipts.resolve(number,previous,model)
    assert len(result['verified'])==1 and len(previous['unbound_or_different'])==len(result['remaining'])+1
    campaign.write(h/f'AUDIT_{number}.json',dict(source=campaign.sha(p),signature=model['signature'],checked=model['checked'],journal=model['journal'],**result))
    print(result['verified'],result['negative'],len(result['remaining']))
if __name__=='__main__':
    import sys
    for n in sys.argv[1:]:run(int(n))
