"""Recover each Library's live card-RNG state from its original registered game and all prior inputs."""
from pathlib import Path
from ... import campaign
from ..registered_event_followups import capture
from ..act_two_registered_grids import source as city
from ..unified_physical_calibration import edition as base

HERE=Path(__file__).resolve().parent
CASES=(3080,3335,3441,3637)
def position(i,module=base):
    historical=capture.HERE/f'CASE_{i}.json'
    record=campaign.read(historical)
    assert record['job']['index']==i and record['actions'][-1]==110
    e,s,f=city.replay(module,record['job'],record['actions'][:-1])
    return record,e,s,f

def recover(i):
    row,e,s,f=position(i)
    before=row['menus'][-1]['before'];after=row['menus'][-1]['after']
    assert row['menus'][-1]['version']==base.interface_signature().state_sha256
    assert f.page==before['page'] and e._raw.packet_sha256==before['packet']
    v=f.state.vector
    start=city.library.reader().random_state(e._source._env)
    page=city.step(s,f,110);finished=city.library.reader().random_state(e._source._env)
    assert page.page==after['page']=='GRID_UNVERIFIED' and not city.legal(page)
    expected,rng=city.library.expected(start)
    offers=[[k['card_identity']['native_id'],int(k['parameters'][1])] for k in e._raw.choice_metadata['choices']]
    assert list(expected)==[x[0] for x in offers] and tuple(rng)==tuple(finished)
    result=dict(index=i,job=row['job'],archive=campaign.sha(capture.HERE/f'CASE_{i}.json'),prefix=len(row['actions']),
        stats=list(v[:5]),keys=list(v[12:15]),deck=before['deck'],belt=before['belt'],relics=before['relics'],
        held=[[city.previous.relic_class(name),n] for name,n in before['relics']],rng=start,end=finished,offers=offers,
        physical=after['physical'],old_public=after['public'],old_gaps=after['gaps'],packet=after['packet'])
    campaign.write(HERE/f'SOURCE_{i}.json',result)
    return result
