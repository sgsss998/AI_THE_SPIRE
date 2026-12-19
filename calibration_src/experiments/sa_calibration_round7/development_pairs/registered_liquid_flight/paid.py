"""Give both controls one extra energy before the lethal card and actually play the returned Strike."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from . import edition
from ..registered_liquid_return_family import source,paired
from ..following_combat.capture import replay,step
from ...death_family.thief_rewards.observation.build import build
HERE=Path(__file__).resolve().parent
@lru_cache
def energy():
    with TemporaryDirectory() as t:return build(t,HERE/'energy.cpp','_r7_single_memory_energy_control')
def run(pos):
    i=1301;real=source.files.read(source.HERE/f'SOUL_1301_{pos}_1.json')
    before=source.files.read(source.HERE/'CAUSAL_1301.json')['start'];job,old=source.original.registration(source.original.FOLDER/'1301.json.gz')
    e,s,f=replay(edition,job,old['actions'][:before-1]);capture=e._source._capture
    used=False;active=f.engine_steps+1
    def patched():
        nonlocal used
        if not used and e._source._env.steps==active:
            energy().grant(e._source._env,active);used=True
        return capture()
    e._source._capture=patched
    try:f=step(s,f,old['actions'][before-1])
    finally:e._source._capture=capture
    assert used
    steps=[41,70,110+pos,12];rows=[];lookup={}
    for ix,r in enumerate(real['rows']):
        if ix:
            prev=f;f=step(s,f,steps[ix-1]);assert not edition.checks.audit_transition(prev,steps[ix-1],f)
        assert not edition.checks.audit_frame(f)
        diffs,menu=paired.compare(e,f,r,lookup,ix==0)
        if f.pending:
            real_flight=tuple(lookup[c['uuid']] for c in r['witness']['flights'] if c['destination']=='DISCARD_PILE')
            assert f.pending==real_flight and 'wait' in r['rights']
            if sorted(menu+[223])==[j for j,b in enumerate(f.supported_actions) if b]:diffs.pop('all_actions',None)
        if 'enemy_slots' in diffs:
            m,n=diffs['enemy_slots'].values()
            if all(x==y or (not x[4] and x[:8]==y[:8]) for x,y in zip(m,n,strict=True)):diffs.pop('enemy_slots')
        rows.append(dict(step=f.engine_steps,energy=f.state.vector[901],hp_slot0=f.state.vector[994],diff=diffs))
    cost=rows[-2]['energy']-rows[-1]['energy'];damage=rows[-2]['hp_slot0']-rows[-1]['hp_slot0']
    assert all(not r['diff'] for r in rows) and cost==real['actual_energy_spent']==int(pos==4) and damage==6,(pos,rows)
    return dict(pos=pos,cost=cost,damage=damage,rows=rows,native=source.files.sha(source.HERE/f'SOUL_1301_{pos}_1.json'))
if __name__=='__main__':
    results=[run(p) for p in (3,4)]
    source.files.write(HERE/'PAID.json',dict(signature=edition.interface_signature().state_sha256,cases=results))
    print([(x['pos'],x['cost'],x['damage']) for x in results])
