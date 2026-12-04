"""Exercise the game's actual relic and key buttons in the retained treasure and Wheel reward inventories."""
from pathlib import Path
import json
from ... import campaign,returned_shop_and_jaw_thorns as edition
from ...shop_range.followup import effects
from ..discovery_mechanics import live,survey
from ..matching_inventory.retail import lookup
from ..following_combat.capture import replay
from ...opening_edges.shrine.session import observer
from ...deep_events.wheel_relics.session import WHEEL,words
from experiments.common_relic193.pools import core_pools
HERE=Path(__file__).resolve().parent

def relic_class(name):
    return 'Courier' if name=='THE_COURIER' else lookup('relics',name)

def position(i,action):
    path=HERE/'cases'/f'{i}.json'
    case=campaign.read(path)
    cfg=case['after']
    job=case['job']
    cards=edition.make_engine(process_words=job['process_rng']['initial_words'],purchase_sound=job['process_rng']['shop_pitch'])._source._backend.CARD_IDS
    potion_ids={survey.POT[p['wire']]:p['id'] for p in effects.POOL if p['wire'] in survey.POT}
    items=[]
    physical=[]
    for r in case['underlying']:
        kind=r['kind']
        if kind=='SKIP':continue
        val=int(r['attributes'][0])
        items.append([kind,relic_class(survey.REL[val]) if kind=='RELIC' else val])
        physical.append('SAPPHIRE_KEY' if kind=='KEY' else kind)
    chest='TREASURE_ROOM' in case['previous_scene']
    assert chest or 'EVENT_SCREEN' in case['previous_scene']
    initial=dict(seed=str(job['seed']),stats=cfg['resources'],keys=cfg['keys'],
                 deck=[[cards[int(c)-1],u] for c,u in cfg['deck']],held=[[relic_class(n),v] for n,v in cfg['relics']],
                 belt=[potion_ids[p] if p else None for p in cfg['belt']],chest=chest,
                 physical=physical,offers=items,action=action)
    if not chest:
        e,s,f=replay(edition,job,case['actions'][:-2])
        assert f.state.vector[9]==WHEEL
        native=observer().audit(e._source._env)
        names,_=core_pools()
        initial['pools']={k:[names[survey.REL[x]] for x in native[k]] for k in ('common','uncommon','rare')}
        initial['misc']=words(native['all_rng'][6])
        initial['relic']=words(native['all_rng'][11])
    return path,case,initial

def run(i,action):
    path,case,initial=position(i,action)
    cfg=case['after']
    job=case['job']
    def prepare(root,display):
        (root/'start').write_text(json.dumps(dict(initial,display=display)))
        return ['-Dspire.r7.relicOffer='+str(root/'start')]
    out=live.run(job['seed'],f'physical-relic-{i}-{action}',[HERE/'RelicOffer.java'],HERE/'peer.py',prepare)
    a,b=out['rows']
    assert a['deck']==initial['deck'] and [a['hp'][0],a['hp'][1],a['gold']]==cfg['resources'][:3]
    assert a['keys']==cfg['keys'] and [x[1] for x in a['relics']]==[x[1]-1 for x in cfg['relics']]
    assert all(a[k]==b[k] for k in ('hp','gold','floor','deck','belt'))
    source=next(r['relic'] for r in a['rows'] if r['reward_type']=='RELIC')
    drop=next(int(r['attributes'][0]) for r in case['underlying'] if r['kind']=='RELIC')
    assert source['id']==core_pools()[0][survey.REL[drop]],(i,source,survey.REL[drop])
    if action=='RELIC':
        assert b['keys']==a['keys'] and b['relics'][:-1]==a['relics'] and b['relics'][-1][0]==source['id']
    else:assert b['relics']==a['relics'] and b['keys']==[a['keys'][0],a['keys'][1],True]
    out.update(initial=initial,source_job=job,source_capture=campaign.sha(path))
    campaign.write(HERE/f'RETAIL_{i}_{action}.json',out)
    print(i,action,source['id'],b['relics'][-1],b['keys'],flush=True)

if __name__=='__main__':
    import sys
    for arg in sys.argv[1:]:
        case,action=arg.split('/')
        run(int(case),action)
