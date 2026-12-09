"""Recheck each registered campfire against its native trace, then play that job to its next outcome."""
from pathlib import Path
import json,time
from ... import campaign
from ...deep_state.historical_routes.current.build_paths.panache.wide.campaign import worker
from .original import HERE,CASES
from . import compare,edition

def run():
    registered=sorted(r['index'] for path in (CASES/'cases').glob('*.json') for r in [campaign.read(path)] if '/REST/REST_ROOM/' in r['previous_scene'])
    assert len(registered)==29
    (HERE/'pairs').mkdir(exist_ok=True);(HERE/'routes').mkdir(exist_ok=True)
    signature=edition.interface_signature().state_sha256
    summaries=[]
    for index in registered:
        receipt=HERE/f'RETAIL_{index}_discard.json'
        while not receipt.exists():
            sample=campaign.read(HERE/'RETAIL_COHORT.json') if (HERE/'RETAIL_COHORT.json').exists() else {}
            if any(r.get('error') and r['index']==index and r['command']=='discard' for r in sample.get('receipts',[])):
                raise ValueError(f'The original trial for {index} requires review.')
            time.sleep(10)
        pair=HERE/'pairs'/f'{index}.json'
        if not pair.exists():compare.check_one(index)
        match=campaign.read(pair)
        assert match['signature']==signature and match['original']==campaign.sha(receipt)
        path=HERE/'routes'/f'{index}.json'
        if path.exists():
            record=campaign.read(path);assert record['signature']==signature
        else:
            case=campaign.read(CASES/'cases'/f'{index}.json')
            ix,blob=worker(case['job'],edition.__name__,2000);game=json.loads(blob)
            assert ix==index and game['determinism']['matched'] and game['seed']==case['job']['seed']
            prefix=0
            for before,after in zip(case['actions'],game['actions']):
                if before!=after:break
                prefix+=1
            record=dict(index=index,signature=signature,source=case['source_trace'],old_prefix=len(case['actions']),
                        same_prefix=prefix,original_receipt=match['original'],pair=campaign.sha(pair),episode=game)
            campaign.write(path,record)
        game=record['episode'];summaries.append(dict(index=index,reason=game['reason'],floor=game['engine_floor'],actions=len(game['actions']),
             clean=game['reason'] in ('loss','win','victory') and not game['first_issue'],first_issue=game['first_issue'],
             checked=campaign.sha(path),original=record['original_receipt']))
        campaign.write(HERE/'ROUTES.json',dict(registered=registered,signature=signature,completed=len(summaries),cases=summaries))
        print(index,game['reason'],game['engine_floor'],len(game['actions']),summaries[-1]['clean'],flush=True)
if __name__=='__main__':run()
