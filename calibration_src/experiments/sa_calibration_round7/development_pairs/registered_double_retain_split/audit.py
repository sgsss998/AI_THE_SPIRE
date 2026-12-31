"""Verify the signed source, full natural rerun and each local original comparison before publishing."""
from pathlib import Path
from hashlib import sha256
import gzip,json
from . import candidate
from ...background_native.offscreen_probe import RETAIL
HERE=Path(__file__).resolve().parent
def digest(path):return sha256(path.read_bytes()).hexdigest()
def load(path):
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open()) as stream:return json.load(stream)
def run():
    case=load(HERE/'CASE_282.json');old=load(HERE/'BASELINE_282.json.gz');new=load(HERE/'RECHECK_ROUTE.json.gz');check=load(HERE/'RECHECK.json')
    index=case['index']
    signature=candidate.interface_signature().state_sha256
    assert index==282 and signature==check['signature']
    assert case['signature']==candidate.base.interface_signature().state_sha256
    assert old['determinism']['matched'] and old['actions']==new['actions'][:244] and len(old['actions'])==244
    assert len(new['actions'])==255 and new['reason']=='loss' and new['engine_floor']==16
    assert new['determinism']['matched'] and new['first_partial'] is None and new['first_semantic'] is None
    assert new['model_interface']==old['model_interface'] and new['model_interface']['actions']==224 and new['model_interface']['observation']==3657
    branches=[]
    for slot in (-1,0,2,3,6):
        label='282' if slot<0 else f'TARGET_{slot}';rp=HERE/f'RETAIL_{label}.json.gz';cp=HERE/f'PAIRED_{label}.json'
        retail=load(rp);pair=load(cp)
        assert retail['source']==RETAIL and retail['status']=='settled' and retail['case']==digest(HERE/'CASE_282.json')
        assert pair['source']==digest(rp) and pair['signature']==signature and pair['instances']==34
        assert len(pair['rows'])==len(retail['rows'])==(12 if slot<0 else 13)
        assert all(not z['differences'] and not z['gaps'] for z in pair['rows'])
        assert [z['hp'] for z in case['states']]==[r['hp'] for r in retail['rows'][:len(case['states'])]]
        split=retail['rows'][11];assert len(split['actors'])==7 and sum(not m['is_gone'] for m in split['actors'])==4
        assert [m['current_hp'] for m in split['actors']]==[18,0,18,16,0,0,16]
        if slot>=0:
            outcome=retail['rows'][12];diff=[m['current_hp']-n['current_hp'] for m,n in zip(split['actors'],outcome['actors'],strict=True)]
            assert diff.count(0)==6 and diff[slot]==6 and split['command']==f'play 1 {slot}'
        branches.append(dict(target=slot if slot>=0 else None,boundaries=len(pair['rows']),instances=pair['instances'],original=digest(rp),paired=digest(cp)))
    result=dict(case=index,baseline=case['signature'],signature=signature,retail_jar=RETAIL,starting_step=233,first_bad_step=244,
        initial_actions=244,final_actions=255,final_floor=16,reason='loss',semantic_issues=0,partial_actions=0,branches=branches,
        total_compared_boundaries=sum(b['boundaries'] for b in branches),physical_menu=load(HERE/'PAIRED_282.json')['rows'][-1]['menu'],
        sources={name:digest(HERE/name) for name in ('CASE_282.json','BASELINE_282.json.gz','RECHECK_ROUTE.json.gz','RECHECK.json','source.py','original.py','session.py','candidate.py','check.py','natural.py','audit.py')})
    (HERE/'VERIFIED.json').write_text(json.dumps(result,indent=2)+'\n');print(index,signature,len(branches),result['total_compared_boundaries'])
if __name__=='__main__':run()
