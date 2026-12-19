"""Replay one independently captured, pre-sale original RNG observation on a fresh simulator clone."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round6.reference import read,write
from ....shop_orrery.kernel import reader as card_reader
from ....death_family.thief_rewards.observation.build import build
from ....wall.verify import step
from ...remaining_goods import current
from ..supplies import session as supply
from ..natural.independent import predict
from .survey import GAME_DATA
HERE=Path(__file__).parent

@lru_cache(maxsize=1)
def kernel():
    with TemporaryDirectory() as tmp:return build(tmp,HERE/'align.cpp','_r7_courier_colored_input')

def check_purchase(env,backend,source):
    if not source.get('shop_pitch_sound'):raise ValueError('Original purchase sound state absent')
    v=tuple(env.observe());before=list(supply.store.stock.stock(v));streams=supply.reader().snapshot(env)
    if (int(source['seed'])!=kernel().source(env) or tuple(map(int,(source['gold'],source['floor'],source['act'])))!=tuple(map(int,v[2:5])) or
        source['ascension']!=v[5] or any(sorted(source['pool'][k])!=sorted(group) for k,group in GAME_DATA['pool'].items()) or
        len(source['pool'])!=len(GAME_DATA['pool'])):raise ValueError('Source is not this run and inventory')
    for key,external in (('card','game_card_rng'),('merchant','merchant_rng')):
        count,a,b=streams[key]
        if (a,b,count)!=tuple(map(int,source[external])):raise ValueError('Seeded stream does not belong to this transaction')
    if source['bias']!=card_reader().random_state(env)[3]:raise ValueError('Rarity context disagrees')
    name,kind,color,quoted=source['bought'];ids=backend.CARD_IDS
    rows=[j for j,row in enumerate(before[:5]) if row[0]==1 and ids[int(row[1])-1]==name and row[3]==quoted]
    holds={supply.store.stock.relic_id(k) for k in ('CALLING_BELL','TORII','CERAMIC_FISH','THE_COURIER')}
    if len(rows)!=1 or set(dict(supply.store.stock.relics(v)))!=holds or set(source['relics'])!={'Calling Bell','Torii','CeramicFish','The Courier'}:
        raise ValueError('Purchase or relic triggers ambiguous')
    slot=rows[0];original=int(before[slot][1])-1;allowed_sound,background,registered,_=source['shop_pitch_sound']
    predicted=predict(source)
    branch=env.clone();kernel().apply(branch,slot,original,quoted,*map(int,source['global_rng']),registered and not (allowed_sound and background))
    if not branch.is_valid(81+slot) or not branch.step(81+slot):raise ValueError('Simulator did not execute the selected physical slot')
    w=tuple(branch.observe());stock=supply.store.stock.stock(w);new=stock[slot]
    actual_streams=supply.reader().snapshot(branch)
    for key,out in (('card','game'),('merchant','merchant')):
        count,a,b=actual_streams[key]
        if [a,b,count]!=predicted[out]:raise ValueError('Receipt RNG disagrees')
    if (ids[int(new[1])-1]!=predicted['item'] or new[3]!=predicted['price'] or w[2]!=predicted['settled_gold'] or
        before[:slot]+before[slot+1:]!=list(stock[:slot]+stock[slot+1:]) or
        supply.store.stock.deck(w)!=supply.store.stock.deck(v)+((original+1,int(before[slot][2])),)):
        raise ValueError('Simulator settlement disagrees')
    return dict(physical_slot=slot,physical_input=81+slot,bought=name,retail_prediction=predicted,simulator_item=ids[int(new[1])-1],simulator_price=int(new[3]),
            simulator_gold=int(w[2]),permanent_deck_grew=int(w[22]-v[22]),source='Purchase-time process randomness injected before the legitimate shelf action on a clone')

def main():
    national=read(HERE.parent/'natural/NATURAL.json')
    src=national['prospective']['before'];e=current.make_engine();s=current.make_session(e);f=s.reset(int(src['seed']))
    for choice in national['physical_controls'][:-1]:
        if not choice['ui_ack']:f=step(s,f,choice['public'])
    result=check_purchase(e._source._env,e._source._backend,src);write(HERE/'PAIRED.json',result)
if __name__=='__main__':main()
