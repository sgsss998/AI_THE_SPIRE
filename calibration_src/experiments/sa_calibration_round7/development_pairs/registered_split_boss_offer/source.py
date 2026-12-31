"""Recover the first true Power Potion draw in the original split Slime Boss encounter."""
import gzip,json
from pathlib import Path
from ..registered_combat_and_merchant_gifts import edition as base
from ... import campaign as files
from ...wall.verify import step,legal
from ...background_native.offscreen_probe import RETAIL
HERE=Path(__file__).resolve().parent
NATIVE=HERE.parent.parent/'background_native/development/random18/slimes02'
PREVIOUS=HERE.parent/'registered_match_recording/REPLAY18_slimes02.json.gz'

def read():
    d=json.loads(gzip.decompress(PREVIOUS.read_bytes()));rows=[json.loads(line) for line in (NATIVE/'ACTIONS.jsonl').read_bytes().splitlines()]
    assert files.sha(NATIVE/'ACTIONS.jsonl')==d['journal_sha256'] and d['signature']['state_sha256']==base.interface_signature().state_sha256
    assert len(rows)==290 and d['rows'][-1]['status']=='stopped' and d['rows'][-1]['index']==261
    return d,rows

def replay(edition,limit=260):
    doc,rows=read();e=edition.make_engine();s=edition.make_session(e);from ..following_combat.session import decision_pages
    e._boss_offer_pages=decision_pages(s);f=s.reset(doc['seed'])
    for r in doc['rows'][:limit]:
        if r['public_action'] is None:
            assert r['status']=='presentation_ack';continue
        assert r['status']=='executed' and f.supported_actions[r['public_action']],(r['index'],f.page,f.action_gaps)
        f=step(s,f,r['public_action'])
        for _,extra in r.get('incidental_actions',[]):f=step(s,f,extra)
    return e,s,f

if __name__=='__main__':
    from ..following_combat.session import decision_pages
    from ...nested_offers import session as offers
    from ...death_family import session as family
    e,s,f=replay(base,259);pages=e._boss_offer_pages
    for a in (70,None):
        r=e._raw;o=family.r3.ordinary.observer().inspect(e._source._env);v=f.state.vector
        print(a,f.page,f.action_gaps,legal(f),r.choice_metadata['selection'],[(x.operation,x.policy_id,x.simulator_id) for x in r.bindings],o,[(z[0],z[1],z[2],z[4],z[6]) for z in family.r3.ordinary.rows(v)],'receipt',getattr(pages,'_split_boss_row',None),'lower',pages._source.action_gaps,legal(pages._source),'faces',offers.available(e,f,'POWER'),flush=True)
        if a:f=step(s,f,a)
