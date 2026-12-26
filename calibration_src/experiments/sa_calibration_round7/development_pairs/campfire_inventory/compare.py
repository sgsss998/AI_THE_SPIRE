"""Compare each native campfire input with a real input through the public policy session."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from ... import campaign
from ...grids.session import POTION
from ....wing_removal_640.session import current_deck
from ...wall.verify import legal
from ..following_combat.capture import replay,step
from . import edition
from .original import HERE,CASES

def counters(row):
    return [row[k] for k in ('hp','max_hp','gold')]

def check_one(index):
    native=campaign.read(HERE/f'RETAIL_{index}_discard.json')
    src=CASES/'cases'/f'{index}.json'
    case=campaign.read(src)
    assert campaign.sha(src)==native['case']
    e,s,f=replay(edition,case['job'],case['actions'][:-1])
    ids=e._source._backend.CARD_IDS
    first=case['actions'][-1];inputs=[];phases=[];deck_source=case['before']['belt']
    belt=[POTION[k]+1 if k else 0 for k in deck_source]
    for row in native['rows']:
        vec=f.state.vector
        assert list(vec[:3])==counters(row)
        cards=current_deck(e)
        assert [(ids[c[0]-1],c[1]) for c in cards]==[(c[1],c[2]) for c in row['deck']]
        assert tuple(belt)==vec[17:17+len(belt)]
        if row['screen']=='GRID':
            picker=e._r7_picker
            assert f.page in ('PERMANENT_CARD_GRID','PERMANENT_CARD_PREVIEW') and not f.action_gaps and f.policy_mask is not None,(index,f.page,f.action_gaps)
            expected_discard={105+i for i,p in enumerate(row['belt']) if p[0]!='Potion Slot' and p[2]}
            assert all(not p[1] for p in row['belt'])
            if row['confirm']:
                assert f.page=='PERMANENT_CARD_PREVIEW' and picker.selected is not None
                expected={172,173}|expected_discard
            else:
                assert tuple(row['shown'])==picker.positions and picker.selected is None
                expected=set(range(110,110+len(row['shown'])))|expected_discard|{173}
            assert expected==set(legal(f)),(index,f.page,expected,legal(f))
        phases.append(dict(native=row['screen'],public=f.page,legal=legal(f),physical=[(c[0],c[1]) for c in cards],resources=counters(row)))
        cmd=row.get('target')
        if cmd is None:break
        if cmd.startswith('slot'):
            aid=110+int(row['sent'].split()[1])
            assert e._r7_picker.positions[aid-110]==row['chosen_position']
        elif cmd.startswith('potion'):
            slot=int(row['sent'].split()[-1]);aid=105+slot;belt[slot]=0
        else:aid={'smith':first,'back':173,'undo':173,'confirm':172}[cmd]
        inputs.append(aid);f=step(s,f,aid)
    result=dict(index=index,job=case['job'],original=campaign.sha(HERE/f'RETAIL_{index}_discard.json'),
        signature=edition.interface_signature().state_sha256,inputs=inputs,physical_position=native['physical_upgraded_position'],phases=phases)
    campaign.write(HERE/'pairs'/f'{index}.json',result)
    return dict(index=index,states=len(phases),actions=len(inputs),position=result['physical_position'])
def run(ids):
    (HERE/'pairs').mkdir(exist_ok=True)
    with ProcessPoolExecutor(2) as pool:
        for r in pool.map(check_one,ids):print(r,flush=True)
if __name__=='__main__':
    import sys
    run([int(x) for x in sys.argv[1:]])
