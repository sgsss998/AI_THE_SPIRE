"""Locate and preserve the actual Duplicator deck and random stream on each full registered route."""
import gzip
import json
from pathlib import Path
from ..registered_family_candidate import campaign,edition
from ..registered_wheel_removal.source import current
from ..following_combat.capture import replay,step
from ..event_deck_selection.session import grid

HERE=Path(__file__).resolve().parent
FILES=campaign.files

def record(index):
    registry=FILES.read(campaign.HERE/'AUDIT_367.json')
    folder=campaign.HERE/'cohort'/registry['signature']/registry['runner']
    summary=FILES.read(folder/'RESULT_0_of_1.json')
    entry=next(row for row in summary['rows'] if row['index']==index)
    path=folder/'routes'/f'{index:04}.json.gz'
    assert FILES.sha(path)==entry['record'] and FILES.sha(folder/'RESULT_0_of_1.json')==registry['report_sha256']
    with gzip.open(path,'rt') as stream: saved=json.load(stream)
    row=saved['row'];prefix=row['actions'];job=saved['identity']['job']
    assert row['first_partial']['step']==len(prefix) and prefix[-1]==110
    engine,session,frame=replay(edition,job,prefix[:-1])
    before=current(engine,frame)
    assert before['event'][-1]==grid.EVENT['DUPLICATOR']
    next_frame=step(session,frame,prefix[-1])
    after=current(engine,next_frame)
    assert after['page']=='GRID_UNVERIFIED' and not after['options']
    assert before['master']==after['master'] and before['held']==after['held']
    refs=[int(x) for x in frame.state.vector[3115:3118]]
    assert {i+1 for i,c in enumerate(before['master']) if c[3]}=={x for x in refs if x}
    packet=dict(job=job,route=entry['record'],signature=registry['signature'],prefix=prefix,before=before,grid=after)
    if any(refs):packet['bottle_refs']=refs
    FILES.write(HERE/f'SOURCE_{index}.json',packet)
    print(index,before['stats'],before['held'],before['belt'],len(before['master']))

if __name__=='__main__':
    import sys
    for i in map(int,sys.argv[1:] or (4865,1504)):record(i)
