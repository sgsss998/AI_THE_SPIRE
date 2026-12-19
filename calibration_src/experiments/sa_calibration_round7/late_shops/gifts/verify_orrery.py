from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import read,write
from .. import survey
from ...wall.verify import step,legal
from ...shop_orrery.kernel import reader
from . import candidate,orrery
def jobs():
    games={r['seed']:r for r in survey.all_gap_rows('discovery-late-10000-v39')}
    for r in read(survey.HERE/'HISTORICAL_106.json'):
        for c in r['shops']:
            for d in c['missing']:
                if d['item']=='ORRERY':yield games[r['seed']],c,d
def exercise(arg):
    r,c,d=arg;e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(r['seed'])
    for a in r['actions'][:c['step']]:f=step(s,f,a)
    v=e._inner._parent.state.vector;initial=reader().random_state(e._source._env)
    entry=dict(seed=r['seed'],step=c['step'],act=int(v[4]),price=d['price'],offered=d['action'] in legal(f),complete=f.policy_mask is not None,held=c['held'])
    if not entry['offered']:return entry
    f=step(s,f,d['action']);assert f.page=='COMBAT_REWARD' and all(i in legal(f) for i in (110,111,112,113,114,176))
    names=e._source._backend.CARD_IDS;v2=e._inner._parent.state.vector;final=reader().random_state(e._source._env)
    faces=[[names[int(z[1])-1]+':'+str(int(z[2])) for z in e._inner.delegate._reward.rows if z[0]==1 and z[3]==g] for g in range(5)]
    group=c['step']%5;index=c['step']%3;f=step(s,f,110+group);assert f.page=='CARD_REWARD'
    f=step(s,f,110+index);after=orrery.base.stock.deck(f.state.vector)
    assert names[after[-1][0]-1]+':'+str(after[-1][1])==faces[group][index]
    f=step(s,f,176);assert f.page=='SHOP_ROOM'
    f=step(s,f,110);w=e._inner._parent.state.vector
    assert w[2]==v[2]-d['price'] and not orrery.base.row_at(w,d['slot'])[0] and w[22]==v[22]+1
    return dict(entry,groups=faces,card_before=initial,card_after=final,selected_group=group,selected_physical=index,return_page=f.page)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:out=list(pool.map(exercise,jobs()))
    write(survey.HERE/'gifts/ORRERIES.json',out);print(len(out),sum(x['offered'] for x in out))
