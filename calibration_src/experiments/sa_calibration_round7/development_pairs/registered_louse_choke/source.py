"""Verified registered routes containing Choke/Horn louse boundaries."""
from pathlib import Path
from functools import lru_cache
from ..registered_enemy_exits import source as previous,edition as parent
from ..registered_enemy_exits.source import campaign,inventory,replay,step,legal
HERE=Path(__file__).resolve().parent
CHOKE=(2484,2601,3311)
HORN=(2076,4741)
TARGETS=CHOKE+HORN
@lru_cache
def register():
    catalog=campaign.read(previous.HERE/'CLASSIFICATION.json')
    assert tuple(catalog['louse']['choke_after_block'])==CHOKE and tuple(catalog['louse']['gremlin_horn_draw_or_energy'])==HORN
    return {i:previous.register()[i] for i in TARGETS}
def before(i,edition=parent):
    job,old,_=register()[i];return replay(edition,job,old['actions'][:-1])
def capture():
    for i in TARGETS:
        e,s,f=before(i);b=inventory(e,f);a=register()[i][1]['actions'][-1];f=step(s,f,a);after=inventory(e,f)
        assert f.action_gaps==('death_boundary_unknown',) and not legal(f)
        src=previous.HERE/'cases'/f'{i}.json'
        cmp=campaign.read(src)
        assert b['raw_rows']==cmp['before']['raw_rows'] and after['raw_rows']==cmp['after']['raw_rows']
        campaign.write(HERE/f'SOURCE_{i}.json',dict(index=i,source=campaign.sha(src),version=parent.interface_signature().state_sha256,
            job=register()[i][0],action=a,before=b,after=after))
        print(i,a,b['rows']['alive'],after['rows']['alive'],flush=True)
if __name__=='__main__':capture()
