"""Match both original game recordings and the executable public coordinates at the registered kill."""
from dataclasses import replace
from pathlib import Path
import json
from ..registered_death_lifecycle import paired as historical
from . import edition,source

def check():
    files=historical.survey.campaign
    data=source.source();job=data['identity']['job'];inputs=data['row']['actions']
    folder=historical.survey.HERE
    on,off=[files.read(folder/f'ORIGINAL_2651_{k}.json') for k in ('present','horn_off')]
    e,s,f=source.replay(edition,job,inputs[:-1]);uuids={};checks=[]
    for i,actual in enumerate(on['rows']):
        if i:
            prev=f;f=source.step(s,f,inputs[-1])
            assert not edition.checks.audit_transition(prev,inputs[-1],f)
        assert not edition.checks.audit_frame(f) and not f.action_gaps and f.policy_mask==f.supported_actions
        public=[a for a,allowed in enumerate(f.policy_mask) if allowed]
        compressed=historical.menu(actual['wire'])
        assert public==[a+10 if 20<=a<30 else a for a in compressed]
        v=list(f.state.vector);world=source.horn.family.r3.ordinary.observer().inspect(e._source._env)
        assert world['physical_order']==[0,-1,1]
        rows=[v[993+j*52:1045+j*52] for j in range(3)]
        assert rows[1][1]==0 and not rows[1][6]
        assert all(r[1]==a['current_hp'] and r[2]==a['max_hp'] for r,a in zip((rows[0],rows[2]),actual['actors'],strict=True))
        v[993:1149]=[*rows[0],*rows[2],*([0]*52)]
        m=tuple(j in compressed for j in range(len(f.policy_mask)))
        view=replace(f,state=replace(f.state,vector=tuple(v)),supported_actions=m,policy_mask=m)
        diffs,_=historical.compare(e,view,actual,uuids,i==0)
        assert not diffs,diffs
        checks.append(dict(step=f.engine_steps,public=public,model_slots=world['physical_order'],
                           source_fixture_targets=[0,1],full_roster_targets=[0,2],fields_different=diffs))
    after=on['rows'][1];control=off['rows'][1]
    assert len(after['witness']['hand'])==len(control['witness']['hand'])+1
    assert len(after['witness']['draw'])==len(control['witness']['draw'])-1
    assert after['player']['energy']==control['player']['energy']+1
    terminal=source.step(s,f,30)
    assert not edition.checks.audit_transition(f,30,terminal)
    groups=source.horn.family.r3.ordinary.observer().inspect(e._source._env)
    assert not groups['in_battle'] or not groups['alive']
    native=files.read(source.HERE/'RETAIL_TARGETS.json')
    natural=files.read(source.HERE/'NATURAL.json')
    assert natural['edition']==edition.interface_signature().state_sha256 and natural['next_action']==30
    native_paths=[folder/f'ORIGINAL_2651_{k}.json' for k in ('present','horn_off')]
    out=dict(index=2651,edition=natural['edition'],installed_jar=native['game'],
             fixed_original_sources={p.name:files.sha(p) for p in native_paths},states=checks,
             bound_physical_cards=len(uuids),direct_retail=files.sha(source.HERE/'RETAIL_TARGETS.json'),
             independent_control=dict(energy=[control['player']['energy'],after['player']['energy']],
                hand=[len(x['witness']['hand']) for x in (control,after)]),
             chosen_action=30,after_live_target_hit=terminal.page,natural=natural)
    files.write(source.HERE/'VERIFIED.json',out)
    print(len(uuids),terminal.page,natural['new_steps'],flush=True)
if __name__=='__main__':check()
