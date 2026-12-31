"""Replay the original signed route and probe each physical Mirror card on independent simulator copies."""
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from experiments.wing_removal_640.session import observer
from ...late_shops.mirror import session as mirror
from ..registered_shop_acquisitions import gift_purchase
from ..registered_remaining_shops import source
from ..registered_book_and_event_transforms import edition
from ..following_combat.capture import replay
from .original import HERE

def run(index):
    file=source.HERE/f'POSITION_{index}.json';doc=source.source.files.read(file)
    engine,session,f=replay(edition,doc['job'],doc['prefix'])
    inner=engine._inner;env=engine._source._env;v=inner._parent.state.vector
    assert f.page=='SHOP_SCREEN'
    store=mirror.base
    candidates=[(j,slot,row) for j,(slot,row) in enumerate(store.shop_rows(v)) if row[:2]==(2,mirror.MIRROR)]
    assert len(candidates)==1
    j,slot,row=candidates[0];words,pitch=engine._courier_reward_process.state(env)
    raw=env.clone()
    gift_purchase.kernel().pay(raw,raw.steps,slot,mirror.MIRROR-1,int(row[3]),*words,pitch)
    assert raw.is_valid(81+slot) and raw.step(81+slot)
    shelf=tuple(raw.observe())
    deck=[list(c) for c in observer().deck(raw)]
    decknames=engine._source._backend.CARD_IDS
    items=[]
    for i,old in enumerate(deck):
        trial=raw.clone();assert trial.is_valid(81+i) and trial.step(81+i)
        vec=tuple(trial.observe())
        now=[list(c) for c in observer().deck(trial)]
        party=tuple(store.stock.relics(vec))
        assert len(now)==len(deck)+1 and deck==now[:-1] and vec[6]==8 and tuple(store.stock.relics(shelf))==party
        items.append(dict(slot=i,old=old,new=now[-1],hp=int(vec[0]),maximum=int(vec[1]),gold=int(vec[2]),
                          card=decknames[int(shelf[323+6*i])-1]))
    info=dict(index=index,source=source.source.files.sha(file),sig=edition.interface_signature().state_sha256,
              version_step=f.engine_steps,offer=110+j,physical=slot,price=int(row[3]),hp=int(v[0]),maximum=int(v[1]),
              balance=int(v[2]),after_gold=int(shelf[2]),initial_proc=doc['job']['process_rng']['initial_words'],
              natural_words=words,pitch=pitch,after_payment=gift_purchase.instant.supplies.reader().snapshot(raw)['math'],
              clone_deck=deck,copies=items,missing=f.action_gaps)
    source.source.files.write(HERE/f'MODEL_{index}.json',info)
    print(index,len(deck),words==tuple(info['initial_proc']),Counter((c['new'][1]-c['old'][1],c['hp']-v[0]) for c in items),flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(run,[4101,4398,4948,5748]))
