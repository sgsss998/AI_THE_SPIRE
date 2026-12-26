"""Exercise every previously absent affordable potion slot and purge entry among the retired Courier cases."""
from pathlib import Path
from experiments.sa_calibration_round6.reference import read,write
from ....wall.verify import step,legal
from ... import survey
from ...mixed_relics import session as relics
from . import current,session
HERE=Path(__file__).parent
def run():
    old=read(survey.HERE/'remaining_goods/COHORT.json')['games'];records={r['seed']:r for r in survey.all_gap_rows('discovery-late-10000-v39')}
    reports=[]
    for match in old:
        for q in match['shops']:
            if q['complete']:continue
            missing=[d for d in q['missing'] if 'THE_COURIER' in q['held'] and d['kind'] in (3,11) or
                     d['item'] in ('WING_BOOTS','HAPPY_FLOWER','LEES_WAFFLE')]
            if not missing:continue
            seed=match['seed'];prefix=records[seed]['actions'][:q['step']]
            def replay():
                engine=relics.install(current.make_engine());s=current.make_session(engine);f=s.reset(seed)
                for a in prefix:f=step(s,f,a)
                return engine,s,f
            for d in missing:
                engine,s,f=replay();v=engine._inner._parent.state.vector;env=engine._source._env;a=d['action']
                if a not in legal(f):
                    reports.append(dict(seed=seed,at=q['step'],item=d['item'],action=a,available=False));continue
                before=session.store.stock.stock(v)[d['slot']]
                streams=session.reader().snapshot(env) if d['kind']==3 else None
                x=step(s,f,a);w=engine._inner._parent.state.vector
                if d['kind']==3:
                    unchanged=v[17:22]==w[17:22]
                    if unchanged:
                        assert v[2]==w[2] and session.store.stock.stock(v)==session.store.stock.stock(w) and session.reader().snapshot(env)==streams
                    else:assert session.receipt(v,w,d['slot'],streams,session.reader().snapshot(env))
                    ledger=dict(paid=int(v[2]-w[2]),original_shelf=list(map(int,before)),new_shelf=list(map(int,session.store.stock.stock(w)[d['slot']])),prior_belt=list(map(int,v[17:22])),final_belt=list(map(int,w[17:22])),bag_refused=unchanged)
                elif d['kind']==11:
                    assert x.page.startswith('SHOP_GRID') and 173 in legal(x)
                    y=step(s,x,173)
                    assert y.page=='SHOP_SCREEN' and y.state.vector[2]==f.state.vector[2]
                    ledger=dict(price=int(before[3]),eligible=len(legal(x)),cancel_refund=True)
                else:
                    assert relics.settled(v,w,d['slot'])
                    ledger=dict(original_hp=list(map(int,v[:2])),hp=list(map(int,w[:2])),paid=int(v[2]-w[2]),held=list(map(int,session.store.stock.relics(w)[-1])))
                reports.append(dict(seed=seed,at=q['step'],item=d['item'],action=a,available=True,complete=f.policy_mask is not None,**ledger))
            write(HERE/'BRANCHES.json',reports)
    print('rows',len(reports),'supported',sum(r['available'] for r in reports),'menus',len({(r['seed'],r['at']) for r in reports}),flush=True)
if __name__=='__main__':run()
