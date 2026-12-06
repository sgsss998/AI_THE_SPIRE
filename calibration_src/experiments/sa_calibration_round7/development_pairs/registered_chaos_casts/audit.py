import gzip,json
from pathlib import Path
from . import capture,receipts
from ... import campaign

def run(number, originals=capture.HERE.parent/'registered_emerald_comparison/originals', output=capture.HERE):
    h=Path(output)
    model=campaign.read(h/f'MODEL_{number}.json')
    p=Path(originals)/f'{number:02}.json.gz'
    previous=json.loads(gzip.decompress(p.read_bytes()));result=receipts.resolve(number,previous,model)
    assert len(result['verified'])==1 and len(previous['unbound_or_different'])==len(result['remaining'])+1
    campaign.write(h/f'AUDIT_{number}.json',dict(source=campaign.sha(p),signature=model['signature'],checked=model['checked'],journal=model['journal'],**result))
    print(result['verified'],result['negative'],len(result['remaining']))
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('numbers',type=int,nargs='+')
    parser.add_argument('--originals',type=Path,default=capture.HERE.parent/'registered_emerald_comparison/originals')
    parser.add_argument('--output',type=Path,default=capture.HERE)
    args=parser.parse_args()
    for n in args.numbers:run(n,args.originals,args.output)
