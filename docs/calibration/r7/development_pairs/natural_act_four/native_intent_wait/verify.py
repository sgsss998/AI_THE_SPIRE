"""Validate the four additional attack readings, recorded at the same original decisions before any game action."""
from pathlib import Path
import json
from hashlib import sha256

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent

def run():
    source=json.loads((ROOT/'full_victory_audit/DIRECT.json').read_bytes())
    expected={r['step']:r['model'] for r in source['pending_original_hud']}
    assert set(expected)=={5,335,336,337}
    anchored=[]
    for room,steps in [('floor1',[5]),('floor27',[335,336,337])]:
        tag='attack-wait-'+room
        inputs=ROOT/f'original-inputs-991784430-{tag}.jsonl'
        capture=ROOT/f'ORIGINAL_OPEN_991784430_{tag}.json'
        r=json.loads(capture.read_bytes());assert r['finish']=='requested prefix matched' and r['first_difference'] is None
        assert r['inputs']==(7 if room=='floor1' else 339) and r['source']=='880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b'
        if room=='floor27':assert r['start_index']==335 and r['source_replay']=='heart-full'
        trail=Path(str(inputs)+'.initial-attack.jsonl');lines=[json.loads(l) for l in trail.read_text().splitlines()]
        for n in steps:
            rows=[t for t in lines if t['step']==n];raw=rows[-1];assert raw['resources']==rows[0]['resources']
            specs=[(m[0],m[1],m[3]) for m in rows[0]['monsters']]
            assert all([(m[0],m[1],m[3]) for m in q['monsters']]==specs for q in rows)
            assert all(m[2]!='DEBUG' for m in raw['monsters'])
            pair=[[m[4],m[5]] if m[2].startswith('ATTACK') else [0,0] for m in raw['monsters']]
            assert pair==expected[n]
            anchored.append(dict(step=n,floor=raw['resources'][3],actual=pair,model=expected[n],initial=rows[0]['monsters'],settled=raw['monsters'],elapsed=raw['elapsed'],policy_inputs_during_observation=0))
    report=dict(separate_followup=True,lineage='same normal original seed and original-generated F27 checkpoint',initially_unavailable=4,followup_compared=4,
              followup_matches=len(anchored),prior_comparable=4911,field_comparisons_with_followup=4911+len(anchored),input_route_seed=991784430,measurements=anchored)
    (HERE/'RESULT.json').write_text(json.dumps(report,indent=2)+'\n');print(report['field_comparisons_with_followup'],anchored)

if __name__=='__main__':run()
