"""Recover the original registered input before the wheel has drawn its uniform prize."""
import gzip,json
from pathlib import Path
from ..registered_boss_relic_offers import source as bell,edition as previous
from ..event_deck_selection import session as deck
from ...deep_events.wheel_relics import session as wheel
from ..following_combat.capture import replay,step,legal
from ... import campaign
HERE=Path(__file__).resolve().parent

def inputs():
    file=bell.HERE/'ROUTE_4151.json.gz'
    summary=campaign.read(bell.HERE/'NATURAL_4151.json')
    assert campaign.sha(file)==summary['archive'] and summary['signature']==previous.interface_signature().state_sha256
    return bell.record(4151)['job'],json.loads(gzip.decompress(file.read_bytes()))['actions']

def current(e,f):
    v=f.state.vector;origin=wheel.observer().audit(e._source._env)
    cards=deck.current_deck(e);ids=e._source._backend.CARD_IDS
    return dict(page=f.page,stats=v[:6],keys=v[12:15],cash=v[10:16],options=legal(f),rows=v[322:328],event=v[6:10],details=v[2968:2986],
        source_rows=[list(a) for a in deck.grid.witness().describe(e._source._env).get('rows',[])],
        master=[[ids[k-1],n,m,b] for k,n,m,b in cards],held=[[bell.paired.native_relic(k),n-1] for k,n in deck.relics(v)],
        belt=[bell.paired.source.POTIONS.get(int(k)) for k in v[17:17+int(v[16])]],rng=wheel.words(origin['all_rng'][6]),
        raw=e._raw.packet_sha256,engine_steps=f.engine_steps)

def run():
    job,seq=inputs();e,s,f=replay(previous,job,seq[:-5]);rows=[]
    for j in range(6):
        row=current(e,f);rows.append(row)
        if j<5:row['action']=seq[-5+j];f=step(s,f,row['action'])
    print([(r['page'],r['event'],r['rng'],r['details'][:3],r.get('action')) for r in rows],flush=True)
    campaign.write(HERE/'SOURCE.json',dict(index=4151,job=job,previous=previous.interface_signature().state_sha256,registered=len(seq),before=rows,archive=campaign.sha(bell.HERE/'ROUTE_4151.json.gz')))
if __name__=='__main__':run()
