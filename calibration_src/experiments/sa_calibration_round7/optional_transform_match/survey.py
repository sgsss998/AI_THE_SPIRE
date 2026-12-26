"""Freeze the old actions, inspect every v34 single transform and matching decision."""
from collections import Counter
import gzip,json
from pathlib import Path
from experiments.sa_calibration_round7 import combat_targets_and_loot as old
from experiments.sa_calibration_round7.wall.verify import step
from experiments.sa_calibration_round6.reference import sha,write
from silent_env.observation import schema

HERE=Path(__file__).resolve().parent
DIR=HERE.parent/'runs/discovery-300-v34'
GAPS={'match_optional_inputs_unverified','single_transform_optional_controls_unverified'}
POT={v+1:k for k,v in schema()['enums']['Potion'].items()} if 'Potion' in schema()['enums'] else {v+1:k for k,v in schema()['enums']['PotionId'].items()}

def records():
    return [json.loads(l) for p in sorted(DIR.glob('shard-*.jsonl.gz')) for l in gzip.open(p,'rt')]

def survey():
    choices=[];by=Counter();rows=records()
    assert len(rows)==300
    for r in rows:
        if not GAPS.intersection(r['action_gap_counts']):continue
        e=old.make_engine();s=old.make_session(e);f=s.reset(r['seed'])
        for i,a in enumerate(r['actions']):
            if set(f.action_gaps)&GAPS:
                v=f.state.vector;single=getattr(e,'_single',None);m=getattr(e,'_match_game',None)
                bottle=[POT.get(v[17+j],v[17+j]) for j in range(int(v[16]))]
                ids=[j for j,on in enumerate(f.supported_actions) if on];by[(f.page,str(bottle))]+=1
                detail=(dict(origin=single.label,rows=single.rows,permitted_rows=single.permitted_rows,selected=single.selected) if single else {})
                choices.append(dict(seed=r['seed'],index=i,page=f.page,action=a,potions=bottle,legal=ids,detail=detail))
            f=step(s,f,a)
    return dict(edition=old.__name__,signature=old.interface_signature().metadata()['state_sha256'],manifest=sha(DIR/'manifest.json'),
                total=len(rows),games=len(set(r['seed'] for r in choices)),decisions=len(choices),groups={str(k):v for k,v in by.items()},rows=choices)

if __name__=='__main__':
    obj=survey();write(HERE/'SURVEY.json',obj);print(obj['groups'])
