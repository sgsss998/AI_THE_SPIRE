"""Preserve the actual F45 Dexterity Potion for one of the two boss fights."""
from .source import HERE,EXISTING,edition,campaign,sim,current
from ...deep_state.historical_routes.current.build_paths.late_branches.port import public
from ...shop_range.audit import POT
from ...wall.verify import legal
def try_line(use_floor):
    g=campaign.read(EXISTING/'full-catalyst.json');e,s,f=sim.at(edition,g['seed'],[]);actions=[];marks=[];problem=None;used=False
    last=None
    for index,a in enumerate(g['actions']):
        v=f.state.vector;floor=int(v[3]);held=[POT.get(w) for w in v[17:17+int(v[16])]]
        if f.done:problem=dict(index=index,ended=True);break
        if floor>=44 and (floor,held)!=last:
            marks.append(dict(original_index=index,at=len(actions),health=int(v[0]),floor=floor,belt=held));last=(floor,held)
        if index==1005:
            assert floor==46 and a==71 and held[1]=='DEXTERITY_POTION';continue
        if floor==use_floor and f.state.vector[7] and not used:
            assert held[1]=='DEXTERITY_POTION' and f.supported_actions[71]
            actions.append(71);f=sim.step(s,f,71);used=True
        if not f.supported_actions[a]:problem=dict(index=index,expected=a,**public(f));break
        actions.append(a);f=sim.step(s,f,a)
    if not used and int(f.state.vector[3])==use_floor and f.state.vector[7] and not f.done:
        assert f.supported_actions[71];actions.append(71);f=sim.step(s,f,71);used=True
    out=dict(source='full-catalyst.json',seed=g['seed'],actions=actions,signature=edition.interface_signature().state_sha256,
        use_floor=use_floor,used=used,marks=marks,problem=problem,end=current(e,f))
    campaign.write(HERE/f'saved-dex-{use_floor}.json',out)
    print('dex',use_floor,len(actions),out['end']['floor'],out['end']['hp'],out['end'].get('held'),problem,flush=True)
if __name__=='__main__':
    for floor in (50,51):try_line(floor)
