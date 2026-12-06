"""Cross-check a single original process from Neow to GAME_OVER against the earlier original archive."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
SEED = 991784430


def raw_file(tag):
    return ROOT / f'original-inputs-{SEED}-{tag}.jsonl.raw.gz'


def input_rows(tag):
    path=ROOT / f'original-inputs-{SEED}-{tag}.jsonl'
    with path.open() as f:return [json.loads(line) for line in f]


def run():
    official=json.loads((ROOT/f'ORIGINAL_OPEN_{SEED}_uninterrupted.json').read_bytes())
    route=json.loads((ROOT/'ACT4_FURTHEST.json').read_bytes())
    assert official['kind'].startswith('fresh original from Neow') and not {'original_save','start_index','source_replay'} & official.keys()
    assert official['inputs']==len(route['actions'])==837 and official['first_difference'] is None
    assert official['finish']=='requested original victory matched' and official['source']=='880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b'
    primary=input_rows('uninterrupted');ordered=[r for r in primary if 'action' in r]
    assert [r['step'] for r in ordered]==list(range(837)) and [r['action'] for r in ordered]==route['actions']
    catalogue={};totals=Counter()
    for tag,start,end in [('heart-full',0,731),('continued-from-f50',731,764),('act-four-door',764,837)]:
        for r in input_rows(tag):
            idx=r['step']
            if 'action' in r and start<=idx<end:
                assert idx not in catalogue
                catalogue[idx]=r
    assert len(catalogue)==837
    for r in ordered:
        saved=catalogue[r['step']]
        for k in ('command','action','actual','page','menu'):assert saved[k]==r[k], (r['step'],k)
        totals.update(r['actual'].keys())
    summary=official['rows'][-1];end=summary['raw']['game_state']
    assert (summary['terminal'],end['screen_type'],end['room_type'],end['screen_state'])==('victory','GAME_OVER','TrueVictoryRoom',{'score':2643,'victory':True})
    assert [end['current_hp'],end['max_hp'],end['gold'],end['floor'],end['act']]==[31,66,74,57,4]
    for k in ('relics','deck','potions'):assert summary['actual'][k]==route['ending'][k]
    milestones={m['index']:m['keys'] for m in route['milestones']}
    for i,label,keys in ((121,'sapphire_key',[False,False,True]),(124,'recall',[True,False,True]),(149,'emerald_key',[True,True,True])):
        row=ordered[i];assert row['menu'][int(row['command'].split()[1])]==label and milestones[i+1]==keys
    transitions=[r for r in primary if r.get('spire_heart')]
    assert [(r['step'],r['only_option']) for r in transitions]==[(764,k) for k in ('continue','attack','continue','approach door')]
    assert all(r['actual']==[2,66,184,52,3,20] for r in transitions)
    assert ordered[764]['actual']['resources']==[50,66,184,52,4,20]
    assert ordered[799]['actual']['enemies']==[['corruptheart',800,800,0]]
    raw=raw_file('uninterrupted');screens=Counter();indices=set()
    with gzip.open(raw,'rt') as stream:
        for l in stream:
            q=json.loads(l);g=q['source']['game_state'];idx=q['step'];screens[g['screen_type']]+=1;indices.add(idx)
            if idx==0:assert g['room_type']=='NeowRoom'
    assert indices==set(range(838)) and screens['GAME_OVER']==1
    result=dict(ordinary_seed=SEED,previously_directed_seed=True,original_start='ordinary Neow, A20 Silent, final act enabled',single_original_process=True,
            library=official['source'],peer=official['peer_sha256'],raw_gzip_sha256=sha256(raw.read_bytes()).hexdigest(),
            inputs=len(ordered),distinct_boundaries=len(indices),physical_original_frames=sum(screens.values()),original_screens=dict(screens),
            corroborating_archive_matches=len(catalogue),corroborating_archive_per_group=dict(totals),
            original_keys_on_route=dict(blue_step=122,red_step=125,green_step=150),original_act4_before=transitions[0]['actual'],original_act4_after=ordered[764]['actual']['resources'],
            actual_heart=ordered[799]['actual']['enemies'],ending=dict(score=2643,won=True,hp=31,max_hp=66,gold=74,combat_floor=56,score_floor=57,room='TrueVictoryRoom'))
    (HERE/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n');print(len(ordered),sum(totals.values()),result['physical_original_frames'],result['ending'])


if __name__=='__main__':run()
