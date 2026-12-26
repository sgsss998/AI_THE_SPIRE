import json
from functools import lru_cache
from tempfile import TemporaryDirectory
from .. import belt
from ..card_potions.session import extension as physical
from ..residual_potions import candidate as sixth
from ...double_split import candidate as seven
from ...campaign import write
from ...wall.verify import step,legal
from . import candidate,session,kernel
HERE=kernel.HERE
@lru_cache(maxsize=1)
def injector():
    with TemporaryDirectory() as tmp:return belt.build(tmp,HERE/'fixture.cpp','_r7_seed15_smoke_fixture')

def initial(parent):
    runtime=candidate.wrap(parent);e=runtime.make_engine();s=runtime.make_session(e);f=s.reset(15)
    prefix=HERE.parents[3]/'native_runtime/compact_fixture_hand_potion193_seed15/hand_audit/commands.jsonl'
    seq=[json.loads(l)['aid'] for l in prefix.open()][:60]
    for a in seq[:-1]:f=step(s,f,a)
    capture=e._source._capture
    def staged():injector().fork(e._source._env);return capture()
    e._source._capture=staged
    try:f=step(s,f,seq[-1])
    finally:e._source._capture=capture
    assert f.policy_mask and legal(f)==[70,71,105,106,110,172,179],(legal(f),f.action_gaps)
    return e,s,f

def data(e,f):
    actual=physical().cards(e._source._env)
    return dict(page=f.page,hp=int(f.state.vector[0]),max_hp=int(f.state.vector[1]),gold=int(f.state.vector[2]),floor=int(f.state.vector[3]),
                belt=list(f.state.vector[17:19]),ticks=f.state.vector[-1],active=bool(f.state.vector[7]),enemy_hp=int(f.state.vector[994]),
                hand=actual[0],discard=actual[1],available=legal(f))

def pair(parent,scenario,inputs,filename):
    original=json.loads((HERE.parent/'residual_potions'/filename).read_text());e,s,f=initial(parent);frames=[data(e,f)]
    for a in inputs:
        f=step(s,f,a);frames.append(data(e,f))
    native=original['potion'];assert len(native)==len(frames),(scenario,len(native),len(frames))
    for real,sim in zip(native,frames):
        g=real['state'];assert (sim['hp'],sim['max_hp'],sim['gold'],sim['floor'])==(g['hp'],real['max_hp'],g['gold'],g['floor'])
        if g['screen']=='COMBAT_REWARD':
            assert sim['page']=='COMBAT_REWARD' and 171 in sim['available'] and not g['choices']
        else:
            assert sim['page']=='DELEGATED' and sim['enemy_hp']==g['monsters'][0][1]
        assert all(bool(a)==(b!='Potion Slot') for a,b in zip(sim['belt'],g['belt']))
    if scenario=='confirm':
        raw=original['potion'][2]['physical_selected'][0][0];assert raw in original['potion'][3]['discard_uuids']
        wanted=e._source._backend.CARD_IDS.index('Strike_G')+1;added=[c for c in frames[3]['discard'] if c[1] not in {x[1] for x in frames[2]['discard']}]
        assert added and any(c[0]==wanted for c in added)
    f=step(s,f,171);assert not f.state.vector[7] and f.state.vector[-1]==0
    return dict(scenario=scenario,original=filename,inputs=inputs,frames=frames,after_proceed=f.page)

def run():
    scenarios=[('wait',[70,71,223],'NATIVE_FRUIT_SMOKE.json'),('confirm',[70,71,172,223],'NATIVE_SMOKE_CONFIRM.json'),
               ('use_fruit',[71,70,223],'NATIVE_FRUIT_DURING_ESCAPE.json')]
    parent7=seven.wrap(sixth);results={}
    for name,p in [('five',sixth),('seven',parent7)]:
        results[name]=[pair(p,*item) for item in scenarios]
    write(HERE/'PAIRED.json',dict(seed=15,old_development_prefix=60,original_fixed_hz=60,
        compared=['current and max hp','gold','floor','pocket occupancy','screen','enemy hp','physical discard on confirm','empty reward continue'],
        timing='ordinary inputs use first modeled tick; original captures have no serialized timer, so absolute tick counts are independently checked in ORIGINAL_CLOCK.json',runs=results))
    print({name:len(x) for name,x in results.items()})
if __name__=='__main__':run()
