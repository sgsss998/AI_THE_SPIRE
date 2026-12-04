from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from experiments.sa_calibration_round6.reference import read,write
from .. import survey
from ...wall.verify import step,legal
from ...shop_orrery.kernel import reader
from . import candidate,session as goods
def jobs():
    games={r['seed']:r for r in survey.all_gap_rows('discovery-late-10000-v39')}
    for r in read(survey.HERE/'HISTORICAL_106.json'):
        for case in r['shops']:
            for d in case['missing']:
                if d['item']=='CAULDRON':yield games[r['seed']],case,d
def exercise(args):
    record,c,d=args;seed=record['seed'];e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(seed)
    for a in record['actions'][:c['step']]:f=step(s,f,a)
    v=e._inner._parent.state.vector;live=e._source._env;initial=goods.effects.reader().streams(live)[0];card_stream=reader().random_state(live)
    expected,final=goods.roll(initial);entry=dict(seed=seed,step=c['step'],act=v[4],price=d['price'],gold=v[2],menu_complete=f.policy_mask is not None,offered=d['action'] in legal(f))
    if not entry['offered']:return entry
    f=step(s,f,d['action']);assert f.page=='COMBAT_REWARD' and list(legal(f))==sorted(legal(f))
    assert all(i in legal(f) for i in range(110,115)) and 176 in legal(f)
    assert [int(f.state.vector[j+1]) for j in range(322,352,6)]==expected
    assert goods.effects.reader().streams(live)[0]==final
    post_card=reader().random_state(live);before=f.state.vector;pos=c['step']%5;slot=before[17:17+int(before[16])]
    if all(slot):
        untouched=step(s,f,110+pos)
        assert untouched.engine_steps==f.engine_steps and untouched.state.vector==f.state.vector;f=untouched
        f=step(s,f,105)
    free=f.state.vector[17:17+int(f.state.vector[16])].index(0);bought=step(s,f,110+pos)
    assert bought.state.vector[17+free]==expected[pos] and bought.state.vector[2]==v[2]-d['price']
    leftover=expected[:pos]+expected[pos+1:]
    assert [int(bought.state.vector[j+1]) for j in range(322,346,6)]==leftover
    back=step(s,bought,176);assert back.page=='SHOP_ROOM'
    shelf=step(s,back,110);end=e._inner._parent.state.vector
    assert goods.base.stock.stock(end)==goods.base.stock.stock(v)[:d['slot']]+((0,)*5,)+goods.base.stock.stock(v)[d['slot']+1:]
    assert end[2]==v[2]-d['price'] and f.state.vector[22]==v[22]
    return dict(entry,potions=expected,selected=pos+1,occupied_belt=free+1,full_belt_rejected=all(slot),return_page=shelf.page,
             card_before=card_stream,card_after=post_card,potion_before=initial,potion_after=final,remaining_bottles=leftover)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:out=list(pool.map(exercise,jobs()))
    write(survey.HERE/'gifts/CAULDRONS.json',out);print(len(out),sum(x['offered'] for x in out))
