"""Distinguish the red louse death timer from a decision about one of three identical enemies."""
from copy import deepcopy
import gzip
import json
from .original import HERE,ROOT,campaign
from ...background_native.offscreen_probe import RETAIL


def verify():
    path=HERE/'RETAIL_louse_hold.json.gz'
    journal=[json.loads(line) for line in (ROOT/'ACTIONS.jsonl').read_bytes().splitlines()]
    with gzip.open(path,'rt') as stream:
        obs=json.load(stream)
    assert obs['status']=='settled' and obs['source']==RETAIL and obs['journal']==campaign.files.sha(ROOT/'ACTIONS.jsonl')
    assert obs['executed']==[dict(index=row['index'],command=row['command']) for row in journal[:107]]
    bridge=HERE.parent/'registered_chests_and_transforms/originals/14.json.gz'
    with gzip.open(bridge,'rt') as stream:
        result=json.load(stream)
    assert result['journal_sha256']==obs['journal']
    findings=[r for r in result['unbound_or_different'] if r['kind']=='uncertain_corpse_powers']
    assert [(r['index'],r['phase']) for r in findings]==[(106,'after'),(107,'before')]
    for item in findings:
        raw=journal[item['index']-1][item['phase']]['raw']['game_state'];obj=raw['combat_state']['monsters'][0]
        assert raw['floor']==7 and obj['is_gone'] and obj['current_hp']==0 and obj['id']=='FuzzyLouseNormal'
        assert [(p['id'],p['amount']) for p in obj['powers']]==[('Curl Up',10)]
        assert item['evidence']['actors']==[dict(id=obj['id'],hp=0,dying=True,dead=False,native={'curlup':10},model={})]
    intervals=[]
    for move,(a,b) in obs['holds'].items():
        positions=[r for r in obs['updates'] if a<=r['frame']<=b]
        assert [r['frame'] for r in positions]==list(range(a,b+1)) and len(positions)>=300
        changes=[];before=None
        for r in positions:
            actors=r['actors'];corpse,*living=actors
            assert len({m['object'] for m in actors})==3 and [m['id'] for m in actors]==['FuzzyLouseNormal']*3
            assert corpse['hp']==0 and corpse['gone'] and corpse['dying'] and corpse['dead']==(corpse['timer']<0)
            assert [m['hp'] for m in living]==[16,12] and all(not m['gone'] for m in living)
            if not changes or changes[-1]['powers']!=corpse['powers']:
                changes.append(dict(tick=r['frame'],powers=corpse['powers'],dead=corpse['dead']))
            canonical=deepcopy(r);del canonical['frame']
            for key in ('dead','timer','powers'):del canonical['actors'][0][key]
            if before is None:before=canonical
            assert canonical==before
        raw=[deepcopy(w['raw']) for w in obs['wire'] if w['sent']==int(move) and a<=w['native_tick']<=b]
        assert len(raw)>=2
        for w in raw:del w['game_state']['combat_state']['monsters'][0]['powers']
        assert all(w==raw[0] for w in raw)
        intervals.append(dict(step=int(move),frames=len(positions),packets=len(raw),states=changes))
    assert [(r['step'],[s['powers'] for s in r['states']]) for r in intervals]==[(106,[{'Curl Up':10},{}]),(107,[{}])]
    out=dict(raw_journal=obs['journal'],native_observation=campaign.files.sha(path),original_game=RETAIL,intervals=intervals,
             native_positions=[(106,'after'),(107,'before')],targets_alive=[16,12],physical_identities=3,
             unchanged_random_streams=['ai','card','shuffle','misc','hp_rng'])
    campaign.files.write(HERE/'LOUSE.json',out)
    return out

if __name__=='__main__':print(verify()['intervals'])
