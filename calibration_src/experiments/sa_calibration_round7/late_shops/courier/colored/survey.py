"""Check whether actual simulated Courier restocking follows the original ordered class pool and quote."""
from pathlib import Path
from collections import Counter
from experiments.sa_calibration_round6.reference import read,write
from ....wall.verify import step
from ....shop_orrery.kernel import reader as card_reader
from ....shop_range.followup.effects import Sequence
from ... import survey
from ...remaining_goods import current
from ..prediction.predict import predict
from ..supplies import session as supply
HERE=Path(__file__).parent
GAME_DATA=next(iter(read(HERE.parent/'prediction/RESULT.json')['same_non_global_inputs'].values()))
FACES={face[0]:face for group in GAME_DATA['pool'].values() for face in group}

def branch(env,v,slot,backend):
    raw=supply.reader().snapshot(env);card=card_reader().random_state(env)
    def original_tuple(data):return (data[1],data[2],data[0])
    row=supply.store.row_at(v,slot);face=FACES[backend.CARD_IDS[int(row[1])-1]]
    src=dict(GAME_DATA,gold=int(v[2]),floor=int(v[3]),act=int(v[4]),bought=[*face,int(row[3])],
         bias=card[3],game_card_rng=original_tuple(raw['card']),merchant_rng=original_tuple(raw['merchant']),
         global_rng=list(raw['math'][1:]))
    clone=env.clone()
    if not clone.is_valid(81+slot) or not clone.step(81+slot):raise ValueError('Conditional item cannot be clicked')
    after=supply.store.row_at(tuple(clone.observe()),slot)
    result={'item':backend.CARD_IDS[int(after[1])-1],'price':int(after[3])}
    predictions=[]
    global_s=Sequence((*raw['math'][1:],0))
    for _ in range(2):
        expected=predict(dict(src,global_rng=[global_s.a,global_s.b]));predictions.append({k:expected[k] for k in ('item','price')});global_s.next()
    return dict(simulated=result,source=src,without_pitch=predictions[0],with_pitch=predictions[1],original_math_rolls_before=raw['math'],simulated_math_after=supply.reader().snapshot(clone)['math'])

def run():
    old=read(survey.HERE/'remaining_goods/COHORT.json')['games']
    records={r['seed']:r for r in survey.all_gap_rows('discovery-late-10000-v39')}
    reports=[]
    for match in old:
        picks=[q for q in match['shops'] if not q['complete'] and 'THE_COURIER' in q['held']]
        if not picks:continue
        r=records[match['seed']];e=current.make_engine();s=current.make_session(e);f=s.reset(match['seed']);pointer=0
        for q in picks:
            for a in r['actions'][pointer:q['step']]:f=step(s,f,a)
            pointer=q['step'];v=e._inner._parent.state.vector
            for offer in q['missing']:
                if offer['kind']==1 and offer['slot']<5:
                    reports.append(dict(seed=match['seed'],step=pointer,slot=offer['slot'],**branch(e._source._env,v,offer['slot'],e._source._backend)))
    for report in reports:
        report['source'].pop('pool')
    write(HERE/'SIMULATOR.json',reports)
    print('Branches',len(reports),'agreement',sum(r['simulated']==r['without_pitch'] for r in reports),sum(r['simulated']==r['with_pitch'] for r in reports))
if __name__=='__main__':run()
