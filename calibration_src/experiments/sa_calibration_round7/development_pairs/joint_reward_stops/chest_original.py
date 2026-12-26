"""Restore the pre-opening treasure state, then let the original game draw and link its own two rewards."""
import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.common_relic193.pools import core_pools
from ...opening_edges.shrine.session import observer
from ...deep_events.wheel_relics.session import words
from ...death_family.thief_rewards.observation.build import build
from ..bowl_doll_followups import source as previous
from ..event_deck_selection import live
from .source import HERE,campaign,replay,step,edition,REL

PLANS={'key-first':['key','extra','leave'],'extra-key':['extra','key','leave'],
       'linked-first':['linked','extra','leave'],'extra-linked':['extra','linked','leave'],'leave':['leave']}
def position():
    case=campaign.read(HERE/'CASE_493.json')
    e,s,f=replay(edition,case['job'],case['actions'][:-1])
    env=e._source._env
    with TemporaryDirectory() as temp:
        info=build(temp,previous.HERE/'inspector.cpp','_r7_last_doll_chest').chest(env)
    ids=core_pools()[0]
    def capture():
        x=observer().audit(env)
        return dict(pools={k:[ids[REL[v]] for v in x[k]] for k in ('common','uncommon','rare')},
            relic=list(words(x['all_rng'][11])),treasure=list(words(x['all_rng'][13])))
    before=capture();f=step(s,f,case['actions'][-1]);after=capture()
    assert e._raw.packet_sha256==case['packet']
    position=dict(size=['SmallChest','MediumChest','LargeChest'][info[0]],
        tier=['COMMON_RELIC','UNCOMMON_RELIC','RARE_RELIC'][info[1]],has_gold=bool(info[2]),before=before,after=after)
    campaign.write(HERE/'CHEST_POSITION.json',position)
    return position
def run(label):
    case=campaign.read(HERE/'CASE_493.json')
    slot=campaign.read(HERE/'CHEST_POSITION.json')
    ids=core_pools()[0]
    originals=[ids[REL[x[1]]] for x in case['rows'] if x[0]==2]
    assert originals==['Bronze Scales','Molten Egg 2']
    cfg=dict(stats=case['stats'],keys=case['stats'][12:15],held=[[previous.relic_class(k),n] for k,n in case['before']['relics']],
        deck=case['deck'],belt=case['belt'],seed=str(case['job']['seed']),chest=slot,choices=PLANS[label])
    def prepare(root,display):
        (root/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.recovered='+str(root/'start')]
    old=previous.HERE/'peer.py'
    text=old.read_text()
    pair="""elif label in ('meal','shuriken'):
                rid={'meal':'MealTicket','shuriken':'Shuriken'}[label]"""
    assert text.count(pair)==1
    new=text.replace(pair,"elif label in ('extra','linked'):\n                rid="+repr(dict(zip(('extra','linked'),originals)))+"[label]")
    with TemporaryDirectory() as temp:
        peer=Path(temp)/'chest_peer.py';peer.write_text(new)
        out=live.run(case['job']['seed'],'last-doll-'+label,[previous.HERE/'RecoveredOffer.java'],peer,prepare)
    assert len(out['rows'])==len(PLANS[label])+1 and out['status']=='settled'
    trace=out['chest_trace'];expected=slot['after']
    assert all(trace[k]==expected['pools'][k] for k in ('common','uncommon','rare'))
    assert all(list(map(int,trace[k]))==expected[k] for k in ('relic','treasure')) and trace['doll']==-2
    first=out['rows'][0]
    assert [r['relic']['id'] for r in first['rewards'] if r['reward_type']=='RELIC']==originals
    out.update(original_plan=PLANS[label],state_source=campaign.sha(HERE/'CHEST_POSITION.json'),peer_source=campaign.sha(old),
        peer_sha256=hashlib.sha256(new.encode()).hexdigest())
    campaign.write(HERE/f'CHEST_{label}.json',out)
    print(label,out['rows'][-1]['hp'],out['rows'][-1]['gold'],out['rows'][-1]['keys'],flush=True)
if __name__=='__main__':
    if sys.argv[1:] == ['position']:position()
    else:
        for label in sys.argv[1:] or PLANS:run(label)
