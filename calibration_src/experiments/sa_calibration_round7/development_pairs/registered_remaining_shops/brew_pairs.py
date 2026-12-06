"""Reissue all fast and delayed native operations at the physical purge grid, including both newly filled slots."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import gzip,json
from . import source,brew_phases,brew
from ..registered_shop_frontiers import sales_audit
from ..registered_shop_acquisitions.cauldron_pairs import assets
from ...ordinary_pairs.brew.session import START,GRANT

BUTTON={'potion use 0':70,'potion discard 0':105,'potion discard 1':106,'key CANCEL':173,'choose 0':110,'confirm':172}
def one(path):
    run=json.loads(gzip.decompress(path.read_bytes()))
    casefile=source.HERE/'POSITION_2859.json';cfg=source.source.files.read(casefile)
    assert run['status']=='settled' and run['source']==sales_audit.RETAIL and run['position']==source.source.files.sha(casefile)
    ed=brew_phases.wrap(source.edition)
    e,s,f=source.source.replay(ed,cfg['job'],cfg['prefix'])
    rows=run['rows'];shelf=rows[1];rack=shelf['shop']['potions'];paid=rows[2]
    assert [b['id'] for b in rack]==['EntropicBrew','LiquidBronze','EntropicBrew'] and [rack[j]['price'] for j in (0,2)]==[111,107]
    assert shelf['cmd']=='choose '+str(len(shelf['choices'])-1) and paid['gold']==shelf['gold']-107==75
    def advance(a):
        nonlocal f
        before=f;f=source.source.step(s,f,a)
        assert not ed.checks.audit_frame(f) and not ed.checks.audit_transition(before,a,f)
    observations=[]
    for i,r in enumerate(rows[3:],3):
        belt=[b[0] for b in r['belt']]
        elapsed=False
        if f.arrivals and any(name!='Potion Slot' for name in belt):
            advance(223);elapsed=True
        assets(e,f,r)
        rng=tuple(int(v) for v in r['physical']['potion'])
        assert brew.fx.reader().streams(e._source._env)[0]==rng
        if f.arrivals:
            assert {i for i,on in enumerate(f.supported_actions) if on}>= {223,173}
            assert not any(f.supported_actions[70:75]) and not any(f.supported_actions[105:110])
            assert f.state.vector[START:START+2]==tuple(GRANT+x for x in f.arrivals)
            assert len(set(f.arrivals))==2
            wrong=replace(f,arrivals=tuple(reversed(f.arrivals)))
            try:ed.checks.audit_frame(wrong)
            except Exception as exc:
                from silent_env.interface import InterfaceMismatch
                assert isinstance(exc,InterfaceMismatch)
            else:raise AssertionError('Swapped grant identities should be rejected')
        if r['page']=='GRID':
            assert f.page==('SHOP_GRID_CONFIRM' if r['shop']['confirm_up'] else 'SHOP_GRID') and not f.action_gaps
            bits={i for i,on in enumerate(f.supported_actions) if on}
            expected={173}
            if r['shop']['confirm_up']:expected.add(172)
            else:
                lookup={uid:k for k,(_,_,uid) in enumerate(r['deck'])}
                positions=[lookup[x['uuid']] for x in r['shop']['cards']]
                assert tuple(positions)==tuple(e._inner._core._session.shop_grid)
                expected.update(110+k for k in range(len(positions)))
            for j,(ident,use,drop) in enumerate(r['belt']):
                if use:expected.add(70+j)
                if drop:expected.add(105+j)
            if f.arrivals:expected.add(223)
            assert bits==expected,(path.name,i,bits,expected)
        else:assert r['page']=='SHOP_SCREEN' and f.page==r['page']
        observations.append(dict(page=f.page,gold=int(f.state.vector[2]),belt=belt,pending=f.arrivals,elapsed=elapsed,rng=rng,raw=r.get('label')))
        if r.get('cmd'):advance(BUTTON[r['cmd']])
    if 'confirm' in run['plan']:
        chosen=rows[3]['shop']['cards'][0]['uuid'];original=rows[3]['deck']
        assert rows[-1]['deck']==[card for card in original if card[2]!=chosen] and len(original)==len(rows[-1]['deck'])+1
    ticks=rows[-1]['physical'].get('belt_changes')
    if path.name.endswith('_ticks.json.gz'):
        assert [r[1] for r in ticks]==[['Potion Slot','Potion Slot'],['AttackPotion','Energy Potion']] and ticks[1][0]==ticks[0][0]+1
    return dict(original=source.source.files.sha(path),branch=path.name,observations=observations,ticks=ticks,
                signature=ed.interface_signature().state_sha256)

if __name__=='__main__':
    paths=sorted(source.HERE.glob('ORIGINAL_2859_*.json.gz'))
    with ProcessPoolExecutor(2) as pool:r=list(pool.map(one,paths))
    assert len(r)==14
    source.source.files.write(source.HERE/'BREW_PUBLIC.json',dict(physical_branches=r,states=sum(len(z['observations']) for z in r)))
    print(len(r),'native branches',sum(len(z['observations']) for z in r),'shop and picker comparisons',flush=True)
