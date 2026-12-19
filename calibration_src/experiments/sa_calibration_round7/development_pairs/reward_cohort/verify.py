"""Replay each prior failure to the real choice, then compare the settled public result with the original."""
from ..following_combat.capture import replay,step
from ... import campaign,returned_shop_and_jaw_thorns as old
from ...event_results import session as game
from ...shop_range.followup import effects
from ..discovery_mechanics import survey
from experiments.common_relic193.pools import core_pools
from . import edition
from .capture import HERE
from .session import receipt

def inventory(engine,f):
    v=f.state.vector
    card_ids=engine._source._backend.CARD_IDS
    names,_=core_pools()
    names=dict(names,RING_OF_THE_SNAKE='Ring of the Snake')
    pots={p['wire']:p['id'] for p in effects.POOL}
    return dict(hp=[int(v[0]),int(v[1])],gold=int(v[2]),floor=int(v[3]),keys=list(map(bool,v[12:15])),
                belt=[pots.get(int(x),'Potion Slot') for x in v[17:17+int(v[16])]],
                deck=[[card_ids[c-1],up] for c,up in game.deck(v)],
                relics=[[names[survey.REL[n]],ctr-1] for n,ctr in game.relics(v)])
def fields(row):
    return dict(hp=row['hp'],gold=row['gold'],floor=row['floor'],keys=row['keys'],
                belt=[p[0] for p in row['belt']],deck=row['deck'],relics=row['relics'])

def one(path):
    _,index,action=path.stem.split('_',2)
    source=campaign.read(HERE/'cases'/f'{index}.json')
    original=campaign.read(path)
    assert original['source_capture']==campaign.sha(HERE/'cases'/f'{index}.json')
    job=source['job']
    e,s,f=replay(edition,job,source['actions'])
    assert inventory(e,f)==fields(original['rows'][0])
    kind='KEY' if action=='SAPPHIRE_KEY' else 'RELIC'
    slot=next(r['slot'] for r in source['underlying'] if r['kind']==kind)
    assert f.supported_actions[110+slot] and not f.action_gaps,(index,action,f.page,f.action_gaps,[(i,a) for i,a in enumerate(f.supported_actions) if a])
    before=tuple(f.state.vector)
    reader=effects.reader()
    start=reader.streams(e._source._env)[1]
    f=step(s,f,110+slot)
    actual=inventory(e,f)
    assert actual==fields(original['rows'][1]),(index,action,actual,fields(original['rows'][1]))
    remaining=[r for r in e._raw.choice_metadata['choices'] if r['kind_name']!='SKIP']
    assert len(remaining)==len(original['rows'][1]['rows']) and not f.action_gaps
    after=f.state.vector
    tests=[]
    if kind=='RELIC':
        wire=int(source['underlying'][slot]['attributes'][0])
        end=reader.streams(e._source._env)[1]
        assert receipt(before,after,'relic',wire,start,end)
        for offset in (0,1,2,3,12,14,17,23,33+2*int(before[23])):
            mutated=list(after);mutated[offset]+=1
            assert not receipt(before,tuple(mutated),'relic',wire,start,end),(index,offset)
            tests.append(offset)
    return dict(index=int(index),action=action,source_sha256=campaign.sha(path),
                parent_offered=110+slot in source['public_actions'],new_offered=True,
                previous_buttons=source['public_actions'],settled=actual,negative_offsets=tests)
def run():
    paths=sorted(HERE.glob('RETAIL_*_*.json'))
    rows=[one(p) for p in paths]
    result=dict(signature=edition.interface_signature().state_sha256,cases=rows)
    print([(r['index'],r['action'],r['parent_offered'],len(r['negative_offsets'])) for r in rows],flush=True)
    campaign.write(HERE/'CHECKED.json',result)
if __name__=='__main__':run()
