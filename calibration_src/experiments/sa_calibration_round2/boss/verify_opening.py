"""Run two conditioned boss openings against independently recorded original successors."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
ARCHIVE=ROOT.parent/'AI_THE_SPIRE_实机验证/20261115_SA验收'
CASES=((ARCHIVE/'bridge/sessions/526ddf2a-7a2a-430d-9065-9d94dcadc041',54072728,829),
       (ARCHIVE/'next_iteration/live_v6/bridge/sessions/074e5f91-3e75-4060-8c12-2c05d14ec03d',54073952,618))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read_case(path,seed):
    with (path/'raw.jsonl').open() as stream:
        raw={d['sequence']:d for d in map(json.loads,stream) if d.get('raw',{}).get('game_state',{}).get('seed')==seed}
    with (path/'attempts.jsonl').open() as stream:
        attempts={d['before']['sequence']:d for d in map(json.loads,stream) if d['event']=='dispatch_intent' and d.get('before') and d['before']['sequence'] in raw}
    return raw,attempts

def receipt(path,raw,d,seq):
    path=path/'results'/f"{d['request_id']}.json"
    result=json.loads(path.read_text())
    assert result['status']=='observed_transition' and result['request_id']==raw[seq+1]['pending_request_id_at_receipt']==d['request_id']
    assert result['before']['raw_hash']==raw[seq]['raw_hash']==d['before']['raw_hash']
    assert result['after']['raw_hash']==raw[seq+1]['raw_hash']
    assert result['action_id']==d['action_id'] and result['command']==d['command']
    return dict(sequence=seq,action=d['action_id'],command=d['command'],before_hash=raw[seq]['raw_hash'],
                after_hash=raw[seq+1]['raw_hash'],receipt_sha256=sha(path),request_id=d['request_id'])

def faces(cards):
    return [[x['id'],bool(x['upgrades'])] for x in cards]

def powers(unit):
    return {x['id']:x['amount'] for x in unit['powers']}

def observed(g):
    c=g['combat_state']; p=c['player']; pp=powers(p)
    enemy=[dict(id=m['id'],hp=m['current_hp'],max_hp=m['max_hp'],block=m['block'],intent=m['intent'],
                weak=powers(m).get('Weakened',0),mode_shift=powers(m).get('Mode Shift',0)) for m in c['monsters']]
    return flatten(dict(hp=p['current_hp'],max_hp=p['max_hp'],energy=p['energy'],block=p['block'],turn=c['turn'],
                hand=faces(c['hand']),selected_hand=faces(g['screen_state'].get('selected',[])),draw_multiset=sorted(faces(c['draw_pile'])),discard_multiset=sorted(faces(c['discard_pile'])),
                exhaust_multiset=sorted(faces(c['exhaust_pile'])),enemies=enemy,hand_selection=g['screen_type']=='HAND_SELECT',
                dexterity=pp.get('Dexterity',0),energized=pp.get('Energized',0)))

def flatten(state):
    enemies=state.pop('enemies')
    for field in ('id','hp','max_hp','block','intent','weak','mode_shift'):
        state['enemy_'+field]=[m[field] if m is not None else None for m in enemies]
    return state

def predict(binary,fixture):
    proc=subprocess.run([binary],input=json.dumps(fixture),capture_output=True,text=True)
    if proc.returncode:
        return None,proc.stderr.strip()
    kernel=json.loads(proc.stdout);state=kernel['views'][-1]
    return normalize_view(state),dict(done=kernel['done'],won=kernel['won'],hand_swaps=kernel['conditional_hand_swaps'])

def normalize_view(state):
    names={'THE_GUARDIAN':'TheGuardian','SLIME_BOSS':'SlimeBoss','SPIKE_SLIME_L':'SpikeSlime_L','ACID_SLIME_L':'AcidSlime_L'}
    for m in state['enemies']:
        if m is not None: m['id']=names.get(m['id'],m['id'])
    return flatten(state)

def row(raw,seq,sim):
    actual=observed(raw[seq]['raw']['game_state'])
    strict={k:[v,sim[k]] for k,v in actual.items() if v!=sim[k]}
    physical=raw[seq]['raw']['game_state']['combat_state']['monsters']
    absent=[i for i,m in enumerate(physical) if i<len(sim['enemy_id']) and sim['enemy_id'][i] is None
            and m['current_hp']==0 and (m['is_dead'] or m['is_gone'] or m['is_dying'])]
    diffs={}
    for field,(a,b) in strict.items():
        if field.startswith('enemy_') and absent and len(a)==len(b) and all(a[i]==b[i] for i in range(len(a)) if i not in absent): continue
        diffs[field]=[a,b]
    return dict(sequence=seq,observed=actual,simulated=sim,differences=diffs,strict_differences=strict,unrepresented_dead_slots=absent)

def compare(path,seed,start,binary):
    raw,attempts=read_case(path,seed); g=raw[start]['raw']['game_state'];c=g['combat_state']; mon,=c['monsters']
    map_seq=max(k for k in raw if k<start and raw[k]['raw']['game_state']['screen_type']=='MAP')
    before=raw[map_seq]['raw']['game_state']
    initial=dict(deck=faces(g['deck']),relics=[[r['id'],r['counter']] for r in g['relics']],potions=[p['id'] for p in g['potions']],
                 hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],hand=faces(c['hand']),enemy=mon['id'],
                 tea_set_charged_before_fight=any(r['id']=='Ancient Tea Set' and r['counter']==-2 for r in before['relics']))
    payload=dict(seed=seed,opening=initial,actions=[])
    sim,error=predict(binary,payload)
    assert sim is not None,error
    result=[row(raw,start,sim)]; selected=[]; bridges=[]; issue=None; k=start
    assert not result[0]['differences']
    while k in attempts and raw[k]['raw']['game_state']['screen_type']!='GAME_OVER':
        d=attempts[k]
        current=receipt(path,raw,d,k)
        next_payload=dict(payload,actions=payload['actions']+[current['action']])
        pred,error=predict(binary,next_payload)
        if pred is None:
            issue=dict(sequence=k,reason=error,dispatch=current)
            break
        payload=next_payload;selected.append(current); k+=1
        comparison=row(raw,k,pred);result.append(comparison)
        if comparison['differences']:
            if (raw[k]['raw']['game_state']['screen_type']=='HAND_SELECT' and k in attempts and
                    attempts[k]['command']=='confirm' and current['command'].startswith('choose ') and
                    raw[k]['raw']['game_state']['screen_state'].get('selected')):
                adjacent=row(raw,k+1,pred)
                if not adjacent['differences']:
                    bridges.append(dict(confirmation=receipt(path,raw,attempts[k],k),successor_comparison=adjacent))
                    k+=1
                    continue
            issue=dict(sequence=k,reason='observed_successor_difference',differences=comparison['differences'])
            break
    final_native=raw[k]['raw']['game_state']
    done=final_native['screen_type']=='GAME_OVER'
    won=bool(final_native.get('screen_state',{}).get('victory',False))
    kernel_end=error if isinstance(error,dict) else None
    if done:
        assert kernel_end is not None and kernel_end['done']==done and kernel_end['won']==won
    exact_rows=[r for r in result if not r['differences']]
    return dict(seed=seed,archive=str(path),source_sha256={f:sha(path/f) for f in ('raw.jsonl','attempts.jsonl')},
                previous_map_sequence=map_seq,fixture=payload,dispatch=selected,comparisons=result,
                confirmed_ui_bridges=bridges,first_strict_difference=next((r for r in result if r['strict_differences']),None),stop=issue,
                terminal=dict(retail_done=done,retail_won=won,kernel=kernel_end),last_sequence=k,last_screen=raw[k]['raw']['game_state']['screen_type'],fully_matched_sim_frames=len(exact_rows),
                strict_groups_matched=sum(len(r['observed'])-len(r['strict_differences']) for r in result),
                groups_matched=sum(len(r['observed'])-len(r['differences']) for r in result),
                groups_applicable=sum(len(r['observed']) for r in result))

def main():
    from experiments.policy_backend_hand_order.candidate import PINNED_BUILD, PINNED_SHA
    assert sha(PINNED_BUILD)==PINNED_SHA
    sources=PINNED_BUILD.parent/'sources'
    lib=sources/'libsts_core.a'
    assert sha(lib)=='99a4bb813305d6461ca783ee75c6381e5791d933062ac47f65e9955b0ad7a9d0' 
    with tempfile.TemporaryDirectory() as directory:
        binary=Path(directory)/'opening'
        subprocess.run(['c++','-std=c++17','-O2','-DNDEBUG','-Wno-shift-count-overflow',
                        '-I'+str(sources/'include'),'-I'+str(sources),'-I'+str(ROOT/'vendor/sts_lightspeed/include'),'-I'+str(ROOT/'vendor/json_include'),
                        str(HERE/'opening.cpp'),str(lib),'-o',str(binary)],check=True)
        results=[compare(*case,binary) for case in CASES]
    report=dict(kernel_library_sha256=sha(lib),source_hashes={n:sha(HERE/n) for n in ('opening.cpp','boss_view.h','verify_opening.py')},
                endpoint='From first settled observed hand until terminal or unresolved mismatch. Only a receipted unique select-confirm is bridged, after comparing its full successor.',results=results)
    (HERE/'OPENINGS.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    for r in results:
        print(r['seed'],len(r['dispatch']),r['groups_matched'],r['groups_applicable'],len(r['confirmed_ui_bridges']),r['stop'],r['last_screen'])

if __name__=='__main__':
    main()
