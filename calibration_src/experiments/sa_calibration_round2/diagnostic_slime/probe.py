"""Natural R2 prefix plus explicitly labelled same-kernel diagnostic; no state injection."""
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from hashlib import sha256
import json
import sys
from experiments.sa_calibration_round1.fidelity.boss import check as old
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.sa_calibration_round2 import release
from silent_env.observation import schema
from silent_env.native_compare import json_hash
from experiments.sa_calibration_round2.frontiers.verify import inventory
from experiments.natural_policy_replay.replay import MONSTER,INTENT

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
ARCHIVE=ROOT.parent/'AI_THE_SPIRE_实机验证/20261115_SA验收/next_iteration/live_v6/bridge/sessions/074e5f91-3e75-4060-8c12-2c05d14ec03d'
SEED=54073952
sys.path.insert(0,str(ROOT/'vendor/sts-lightspeed-toolkit'))
from verify.lightspeed_adapter import monster_id

def digest(p):return sha256(p.read_bytes()).hexdigest()
def build_prefix():
    held={}
    def engine():held['engine']=release.make_engine();return held['engine']
    def session(e):held['session']=release.make_session(e);return held['session']
    local=_local_dependencies(old.check,release=SimpleNamespace(make_engine=engine,make_session=session))
    result=local(ARCHIVE,SEED)
    e,s=held['engine'],held['session'];f=s._frame
    assert result['stop']['sequence']==526 and result['stop']['kind']=='unavailable_archived_action'
    return result,e,s,f

def checkpoint(e,f):
    raw=e._source._current;core=e._source._env
    return dict(public_page=f.page,public_supported=[i for i,b in enumerate(f.supported_actions) if b],public_gaps=list(f.action_gaps),
      public_vector=list(f.state.vector),source_vector=list(raw.state.vector),source_frame_id=raw.frame_id,source_steps=raw.engine_steps,
      kernel_steps=core.steps,kernel_floor=core.floor,kernel_done=core.done,kernel_won=core.won,kernel_lost=core.lost,
      lower_supported=[i for i,b in enumerate(e._current.supported_actions) if b],lower_page=e._current.page,
      kernel_valid=[i for i,b in enumerate(core.mask()) if b],bindings=[asdict(b) for b in raw.bindings])

def powers(native,vector,base,name):
    fields=next(b['fields'] for b in schema()['base_blocks'] if b['name']==name)
    aliases={'weak':'weakened','regen':'regeneration'}
    model={aliases.get(old.norm(field['name'][7:]),old.norm(field['name'][7:])):int(vector[base+i])
      for i,field in enumerate(fields) if field['name'].startswith('status_') and vector[base+i]}
    retail={old.norm(p['id']):p['amount'] for p in native if p['amount']}
    return dict(original=retail,model=model,matched=retail==model)

def compare(packet,frame,e):
    g=packet['raw']['game_state'];v=frame.state.vector;cb=g.get('combat_state');truth=old.public(packet['raw']);model=old.simulated(frame,e)
    pairs={k:(x,model.get(k)) for k,x in truth.items()};pairs.update(inventory(g,frame,e._source._backend))
    pairs['keys']=([g['public_run_keys'][k] for k in ('ruby','emerald','sapphire')],list(map(bool,v[12:15])))
    if cb:
        pairs['piles']=([len(cb[k]) for k in ('draw_pile','discard_pile','exhaust_pile')],list(map(int,v[1765:1768])))
        native=[];sim=[]
        for j,m in enumerate(cb['monsters']):
            k=993+52*j
            native.append([m['id'],m['current_hp'],m['max_hp'],m['block']]);sim.append([monster_id(e._source._backend.MONSTER_NAMES[int(v[k])-1]),int(v[k+1]),int(v[k+2]),int(v[k+3])])
            if m['current_hp']>0 and not m['is_gone']:
                pairs[f'living_intent_{j}']=([m['intent'],m['move_adjusted_damage'] if m['intent'].startswith('ATTACK') else 0,m['move_hits'] if m['intent'].startswith('ATTACK') else 0],
                  [INTENT.get(int(v[k+7])),int(v[k+8]),int(v[k+9])])
        pairs['monsters']=(native,sim)
    out={k:dict(original=a,model=b,matched=a==b) for k,(a,b) in pairs.items()}
    if cb:
        out['player_powers']=powers(cb['player']['powers'],v,898,'player')
        for j,m in enumerate(cb['monsters']):out[f'monster_powers_{j}']=powers(m['powers'],v,993+52*j,'monsters')
    return out

def continuation(e,s,f,raw):
    trace=[];stopped=None;first_difference=None;residuals=[];direct=False
    def split(packet,checks):
        bad={k:x for k,x in checks.items() if not x['matched']};known={}
        for j,m in enumerate(packet['raw']['game_state'].get('combat_state',{}).get('monsters',[])):
            k=f'monster_powers_{j}'
            v=e._source._current.state.vector;base=993+52*j
            if k in bad and m['current_hp']==0 and m.get('is_dead') is True and not m['powers'] and v[base+4] and not v[base+6]:
                if bad[k]['original']=={} and bad[k]['model']=={'sporecloud':2}:known[k]=bad.pop(k)
        return bad,known
    dispatches=[d for d in map(json.loads,(ARCHIVE/'attempts.jsonl').open()) if d.get('event')=='dispatch_intent' and d.get('kind')=='policy' and (d.get('before') or {}).get('sequence',0)>=526 and (d.get('before') or {}).get('raw',{}).get('game_state',{}).get('seed')==SEED]
    for d in dispatches:
        seq=d['before']['sequence'];aid=d['action_id'];before=raw[seq]
        checks=compare(before,f,e);bad,known=split(before,checks)
        row=dict(original_sequence=seq,original_action=aid,command=d['command'],request_id=d['request_id'],before=checks)
        if bad:
            stopped=dict(kind='first_checked_state_difference',sequence=seq,differences=bad);row['status']='not_dispatched';trace.append(row);break
        source=e._source;point=source._current;core=source._env;lower=e._current
        binding=next((b for b in point.bindings if b.policy_id==aid),None)
        row['same_frame_source_binding']=None if binding is None else asdict(binding)
        row['source_steps_before']=point.engine_steps
        row['kernel_valid_actions']=[i for i,b in enumerate(core.mask()) if b]
        row['all_source_bindings']=[asdict(b) for b in point.bindings]
        row['typed_source_choices']=[dict(slot=c['slot'],kind=c['kind_name'],parameters=list(c['parameters']),simulator_id=c['sim_action'],legal=c['legal'],
          card_native_id=None if c.get('card_identity') is None else c['card_identity'].get('native_id'),source_ref=dict(c['source_ref'])) for c in point.choice_metadata['choices']]
        row['kernel_valid']=bool(binding and core.is_valid(binding.simulator_id));row['lower_supported']=[i for i,b in enumerate(lower.supported_actions) if b]
        assert point.engine_steps==core.steps
        if not direct:assert e._raw is point and point.engine_steps==lower.engine_steps
        if binding is None or not row['kernel_valid']:
            stopped=dict(kind='no_reliable_executable_mapping',sequence=seq,action=aid);row['status']='not_dispatched';trace.append(row);break
        # Card face and target are checked against the original physical row, before sending once.
        if aid<70:
            g=before['raw']['game_state'];h=g['combat_state']['hand'];i=aid%10;k=1253+6*i
            assert (e._source._backend.CARD_IDS[int(point.state.vector[k])-1],int(point.state.vector[k+1]))==(h[i]['id'],h[i]['upgrades'])
            assert h[i]['is_playable'] and binding.operation=='fixed'
            if aid>=10:
                j=aid//10-1;assert MONSTER[int(point.state.vector[993+52*j])]==g['combat_state']['monsters'][j]['id'] and g['combat_state']['monsters'][j]['current_hp']>0
            row['physical_card']=dict(id=h[i]['id'],upgrades=h[i]['upgrades'],uuid=h[i]['uuid'],hand_slot=i,target_slot=aid//10-1 if aid>=10 else None)
        elif aid==170:assert binding.simulator_id==80 and d['command']=='end'
        elif before['raw']['game_state']['screen_type']=='COMBAT_REWARD' and 110<=aid<170:
            selected=before['raw']['game_state']['screen_state']['rewards'][aid-110]
            choice=point.choice_metadata['choices'][binding.choice_row]
            assert selected['reward_type']=='GOLD' and choice['kind_name']=='GOLD' and choice['parameters'][0]==selected['gold']
            row['physical_reward']=dict(kind='GOLD',amount=selected['gold'],source_choice=choice['slot'])
        else:
            stopped=dict(kind='no_independent_physical_binding',sequence=seq,action=aid);row['status']='not_dispatched';trace.append(row);break
        receipt_path=ARCHIVE/'results'/f"{d['request_id']}.json";receipt=json.loads(receipt_path.read_bytes());after=receipt['after'];aq=after['sequence']
        assert receipt['status']=='observed_transition' and receipt['command']==d['command'] and receipt['action_id']==aid
        assert receipt['before']['raw_hash']==before['raw_hash']==json_hash(before['raw']) and after['raw_hash']==raw[aq]['raw_hash']==json_hash(after['raw'])
        assert raw[aq]['pending_request_id_at_receipt']==d['request_id']
        row['receipt_sha256']=digest(receipt_path);row['original_after_sequence']=aq
        old_steps=core.steps
        if not direct and lower.supported_actions[aid]:
            try:f=e.step(aid,frame_id=lower.frame_id,action_version=lower.action_version)
            except Exception as error:
                row['lower_rejection']=repr(error)
                assert core.steps==old_steps and source._current is point
                direct=True
        else:direct=True
        if direct:
            source.step(aid,frame_id=point.frame_id)
            current=source._current
            f=SimpleNamespace(state=current.state,page='KERNEL_DIAGNOSTIC',engine_steps=current.engine_steps,done=current.done)
            row['dispatch_layer']='candidate_source_same_frame_binding'
        else:row['dispatch_layer']='lower_engine_with_same_frame_source_binding'
        assert e._source._env is core and core.steps==old_steps+1
        current=source._current
        after_checks=compare(raw[aq],f,e);bad,known=split(raw[aq],after_checks)
        all_differences={k:x for k,x in after_checks.items() if not x['matched']}
        if all_differences and first_difference is None:first_difference=dict(sequence=aq,differences=all_differences)
        if known:residuals.append(dict(sequence=aq,fields=known))
        row.update(status='same_kernel_action_executed',source_steps_after=core.steps,after=after_checks,source_vector=list(current.state.vector),source_packet_sha256=current.packet_sha256)
        row['known_dead_spore_residual']=known
        trace.append(row)
        if bad:
            stopped=dict(kind='first_checked_state_difference',sequence=aq,differences=bad);break
        if core.done:stopped=dict(kind='natural_kernel_terminal',sequence=aq,won=core.won,lost=core.lost);break
    return dict(trace=trace,stop=stopped,first_observation_difference=first_difference,known_dead_spore_residuals=residuals,
      narrow_continuation='Only Spore Cloud 2 on an independently settled, empty-power, untargetable dead slot is separated. No model state rewritten; all other compared fields must agree.',diagnostic_actions=sum(r['status']=='same_kernel_action_executed' for r in trace),
      final_kernel=dict(floor=e._source._env.floor,steps=e._source._env.steps,done=e._source._env.done,won=e._source._env.won,lost=e._source._env.lost),
      final_source_vector=list(e._source._current.state.vector))

def main():
    started=datetime.now().isoformat();signature=release.interface_signature().metadata()
    prefix,e,s,f=build_prefix();point=checkpoint(e,f)
    raw={r['sequence']:r for r in map(json.loads,(ARCHIVE/'raw.jsonl').open()) if r.get('raw',{}).get('game_state',{}).get('seed')==SEED}
    extra=continuation(e,s,f,raw)
    result=dict(started=started,finished=datetime.now().isoformat(),signature=signature,signature_unchanged=signature==release.interface_signature().metadata(),
      prefix=prefix,at_526=point,continuation=extra,source_sha256={'checker':digest(Path(__file__)),'old_prefix_checker':digest(Path(old.__file__))},
      training_steps=0,new_original_processes=0,state_injections=0)
    out=HERE/'runs'/datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True,exist_ok=False)
    (out/'RESULT.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    (out/'RUNNER_SNAPSHOT.py').write_bytes(Path(__file__).read_bytes())
    print(out);print({k:v for k,v in extra.items() if k not in ('trace','final_source_vector')})
if __name__=='__main__':main()
