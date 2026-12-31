"""Replay retail actions against a supplied session. A one-sided continue needs a map receipt."""
from hashlib import sha256
from pathlib import Path
import json
import argparse

from experiments.sa_calibration_round1.fidelity.boss.check import map_alignment, public, simulated, norm
from silent_env.native_compare import json_hash
from experiments.natural_policy_replay.replay import MONSTER, INTENT
from . import session as candidate

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
ARCHIVE=ROOT.parent/'AI_THE_SPIRE_实机验证/20261115_SA验收/bridge/sessions/526ddf2a-7a2a-430d-9065-9d94dcadc041'
SEED=54072726


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def ordered_cards(rows):
    return [(c['id'], c['upgrades']) for c in rows]


def inventory(game, frame, backend):
    v=frame.state.vector
    return {
        'permanent_deck': (ordered_cards(game['deck']),
                           [(backend.CARD_IDS[int(v[i])-1],int(v[i+1])) for i in range(706,898,2) if v[i]]),
        'relics': ([(norm(r['id']),r['counter']) for r in game['relics']],
                   [(norm(backend.RELIC_NAMES[int(v[i])-1]), int(v[i+1])-1) for i in range(32,112,2) if v[i]]),
        'potions': ([norm(p['id']) for p in game['potions']],
                    [norm(backend.POTION_NAMES[int(i)-1]) if i else 'potionslot' for i in v[17:17+int(v[16])]])
    }


def combat_compare(packet, f, e, route):
    g=packet['raw']['game_state']; cb=g['combat_state'];v=f.state.vector
    truth=public(packet['raw']); model=simulated(f,e)
    fields={k:(t,model.get(k)) for k,t in truth.items()}
    fields.update(inventory(g,f,e._source._backend))
    fields['keys']=([g['public_run_keys'][k] for k in ('ruby','emerald','sapphire')],list(map(bool,v[12:15])))
    fields['map_position']=([route['x'],route['y']],list(map(int,v[10:12])))
    fields['piles']=([len(cb[k]) for k in ('draw_pile','discard_pile','exhaust_pile')],list(map(int,v[1765:1768])))
    native=[];model_monsters=[]
    for m in cb['monsters']:
        damage=m['move_adjusted_damage'] if m['intent'].startswith('ATTACK') else 0
        hits=m['move_hits'] if m['intent'].startswith('ATTACK') else 0
        native.append([m['id'],m['current_hp'],m['max_hp'],m['block'],m['intent'],damage,hits])
    for j in range(993,1253,52):
        if v[j]:model_monsters.append([MONSTER[int(v[j])],int(v[j+1]),int(v[j+2]),int(v[j+3]),INTENT.get(int(v[j+7])),int(v[j+8]),int(v[j+9])])
    fields['monster_rows']=(native,model_monsters)
    return {k:dict(original=a,model=b,matched=a==b) for k,(a,b) in fields.items()}


def assert_group_post(g, frame, backend):
    cb=g['combat_state'];v=frame.state.vector
    expected={
        'monster_hp':[m['current_hp'] for m in cb['monsters']],
        'enemy_slots':[m['id'] for m in cb['monsters']],
        'player_hp_energy_block_vulnerable':[g['current_hp'],cb['player']['energy'],cb['player']['block'],
               sum(p['amount'] for p in cb['player']['powers'] if p['id']=='Vulnerable')],
        'potion_belt':[norm(p['id']) for p in g['potions']],
        'hand':ordered_cards(cb['hand'])
    }
    actual={
        'monster_hp':[int(v[j+1]) for j in range(993,1253,52) if v[j]],
        'enemy_slots':[MONSTER[int(v[j])] for j in range(993,1253,52) if v[j]],
        'player_hp_energy_block_vulnerable':list(map(int,[v[0],v[901],v[900],v[911]])),
        'potion_belt':[norm(backend.POTION_NAMES[int(z)-1]) if z else 'potionslot' for z in v[17:17+int(v[16])]],
        'hand':[(backend.CARD_IDS[int(v[j])-1],int(v[j+1])) for j in range(1253,1313,6) if v[j]]
    }
    differing={k for k,v in expected.items() if actual[k]!=v}
    assert not differing, f'Group attack outcome differs: {sorted(differing)}'
    return actual


def original_archive():
    frames={}
    for line in (ARCHIVE/'raw.jsonl').open():
        r=json.loads(line)
        if (r['raw'].get('game_state') or {}).get('seed')==SEED:
            assert r['raw_hash']==json_hash(r['raw'])
            frames[r['sequence']]=r
    return frames


def grid_evidence(g, f, b):
    s=g['screen_state'];v=f.state.vector
    options=[(int(v[i+1]),int(v[i+2])) for i in range(322,706,6) if v[i]==1]
    displayed=[(b.CARD_IDS[cid-1],up) for cid,up in options]
    positions=[int(n)-203 for n in v[2684:2748] if n]
    original=[(q['id'],q['upgrades'],q['uuid']) for q in s['cards']]
    assert displayed==[(a,u) for a,u,_ in original]
    assert [g['deck'][j]['uuid'] for j in positions]==[uuid for _,_,uuid in original]
    checked=[]
    for j,d in enumerate(s['cards']):
        if int(v[322+6*j+3]):checked.append(d['uuid'])
    # This older grid packet exposes confirm_up but keeps selected_cards empty.
    # Selection is independently identified by the prior choose-row receipt and the subsequent permanent UUID.
    assert bool(f.supported_actions[172]) == s['confirm_up']
    assert checked == ([original[0][2]] if s['confirm_up'] else [])
    return dict(options=[dict(id=a,upgrades=u,uuid=i,deck_slot=k) for (a,u,i),k in zip(original,positions,strict=True)],
                selected=checked,retail_selected_list=s['selected_cards'],confirm=bool(f.supported_actions[172]),model_choices=[i for i,a in enumerate(f.supported_actions) if a])


def at_smith():
    # Replay the receipts up to the untouched smithing decision.
    raw=original_archive()
    e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(SEED)
    for i in range(185,270):
        q=raw[i];rid=q['pending_request_id_at_receipt']
        if not rid:continue
        request=json.loads((ARCHIVE/'results'/f'{rid}.json').read_bytes())
        if request['command']=='state' or i==264:continue
        f=s.step(request['action_id'],frame_id=f.frame_id,action_version=f.action_version)
    return e,s,f


def apply(s,f,a):
    return s.step(a,frame_id=f.frame_id,action_version=f.action_version)


def run(entry=candidate, *, until=335, on_frame=None, on_after=None):
    raw=original_archive()
    e=entry.make_engine();s=entry.make_session(e);f=s.reset(SEED)
    acted=[];bridges=[];notes=[];stop=None;last=None
    for i in range(min(raw)+1,until+1):
        packet=raw[i]; rid=packet['pending_request_id_at_receipt']
        if not rid:continue
        receipt=ARCHIVE/'results'/f'{rid}.json'
        q=json.loads(receipt.read_bytes())
        if q.get('command')=='state':continue
        if q['status']!='observed_transition' or q.get('action_id') is None:
            stop=dict(reason='unbound_command',sequence=i,status=q['status']);break
        bef=q['before'];seq=bef['sequence'];gb=bef['raw']['game_state'];ga=packet['raw']['game_state'];aid=q['action_id']
        assert bef['raw_hash']==json_hash(bef['raw'])==raw[seq]['raw_hash']
        assert q['after']['raw_hash']==packet['raw_hash'] and gb['seed']==ga['seed']==SEED
        old=public(bef['raw']);new=simulated(f,e)
        checks={k:(v,new.get(k)) for k,v in old.items()}
        checks.update(inventory(gb,f,e._source._backend))
        differences={k:dict(original=a,model=b) for k,(a,b) in checks.items() if a!=b}
        if differences:
            unique=(gb['screen_type']=='EVENT' and gb.get('choice_list')==['离开'] and aid==110 or
                    gb['screen_type']=='REST' and not gb.get('choice_list') and gb['screen_state']['has_rested'] and aid==171)
            if set(differences)=={'screen'} and unique and ga['screen_type']=='MAP' and new['screen']=='map':
                aligned=map_alignment(packet['raw'],f,e,s)
                assert not aligned['differences']
                bridges.append(dict(original_input=seq,original_output=i,aid=aid,request=rid,
                                    receipt_sha256=sha(receipt),aligned=aligned))
                continue
            if (seq==319 and gb['screen_state'].get('event_id')=='Mushrooms' and gb.get('choice_list')==['战斗']
                    and aid==110 and set(differences)=={'screen'} and new['screen']=='combat' and ga['screen_type']=='NONE'):
                stable=raw[i+1]
                readback=ARCHIVE/'results'/f"{stable['pending_request_id_at_receipt']}.json"
                observed=json.loads(readback.read_bytes())
                assert observed['command']=='state' and observed['status']=='query_observation'
                assert observed['before']['raw_hash']==packet['raw_hash'] and observed['after']['raw_hash']==stable['raw_hash']
                chosen_route,=raw[317]['raw']['game_state']['screen_state']['next_nodes']
                assert raw[317]['raw']['game_state']['choice_list']==['x='+str(chosen_route['x'])]
                compared=combat_compare(stable,f,e,chosen_route)
                if all(field['matched'] for field in compared.values()):
                    bridges.append(dict(original_input=seq,original_output=i,aid=aid,request=rid,
                                        receipt_sha256=sha(receipt),aligned_combat=compared,stable_query=i+1,
                                        query_sha256=sha(readback),new_simulator_steps=0))
                    continue
                differences['after_stable_original_fight']=dict(unmatched={k:v for k,v in compared.items() if not v['matched']})
            stop=dict(reason='field_difference',sequence=seq,aid=aid,floor=gb['floor'],page=f.page,differences=differences);break
        if not f.supported_actions[aid]:
            stop=dict(reason='unsupported',sequence=seq,aid=aid,floor=gb['floor'],page=f.page,gaps=list(f.action_gaps),
                      choices=[j for j,b in enumerate(f.supported_actions) if b],command=q['command'],
                      original_game_screen=gb['screen_type'], model_state=f.state.vector[:32]);break
        if on_frame is not None: on_frame(seq,gb,e,s,f)
        features={}
        if seq in (269,270):
            features['grid']=grid_evidence(gb,f,e._source._backend)
        if seq in (268,269,270,271):
            features['before_deck_sha256']=sha256(json.dumps(ordered_cards(gb['deck'])).encode()).hexdigest()
            features['upgraded_target_uuid']=gb['deck'][1]['uuid']
        if seq in (324,334):
            cb=gb['combat_state']
            v=f.state.vector
            orig_hp=[x['current_hp'] for x in cb['monsters']]
            sim_hp=[int(v[j+1]) for j in range(993,1253,52) if v[j]]
            assert orig_hp==sim_hp
            features['original_pre_hp']=orig_hp
        before_vector=f.state.vector
        f=s.step(aid,frame_id=f.frame_id,action_version=f.action_version)
        if seq in (269,270):
            before,after=gb['deck'],ga['deck'];v=f.state.vector
            assert [c['uuid'] for c in before]==[c['uuid'] for c in after]
            original_changes=[(k,c['uuid'],c['upgrades'],d['upgrades']) for k,(c,d) in enumerate(zip(before,after,strict=True)) if c['upgrades']!=d['upgrades']]
            model_changes=[(k,int(before_vector[707+2*k]),int(v[707+2*k])) for k in range(len(before)) if before_vector[707+2*k]!=v[707+2*k]]
            assert [(j,old,new) for j,_,old,new in original_changes]==model_changes
            assert len(model_changes)==int(seq==270)
            if seq==270: assert original_changes==[(1,gb['screen_state']['cards'][0]['uuid'],0,1)]
            features.update(original_permanent_changes=original_changes,model_permanent_changes=model_changes)
        if seq in (279,312,313,314,316):
            v=f.state.vector;bk=e._source._backend
            reads=inventory(ga,f,bk)
            # This old bridge posted the empty reward page before the card obtain effect completed.
            # Its original state-only refresh (315->316) is paired with the same simulator result.
            settled=ga;settlement=None
            if seq==314 and reads['permanent_deck'][0]!=reads['permanent_deck'][1]:
                refreshed=raw[i+1]
                query=ARCHIVE/'results'/f"{refreshed['pending_request_id_at_receipt']}.json"
                proof=json.loads(query.read_bytes())
                assert proof['command']=='state' and proof['before']['raw_hash']==packet['raw_hash']
                assert proof['after']['raw_hash']==refreshed['raw_hash']
                settled=refreshed['raw']['game_state'];settlement=i+1
                reads=inventory(settled,f,bk)
                features['arrival_timing']={'first_original_deck':len(ga['deck']),'r1_initial_deck':int(v[22]),
                                            'later_original_deck':len(settled['deck']),'read_only_sequence':settlement}
            assert all(a==b for a,b in reads.values()) and settled['gold']==int(v[2])
            features['assets_after']={'wallet':int(v[2]),'deck_size':int(v[22]),'relics':reads['relics'][0],
                                      'potions':reads['potions'][0],'model_page':f.page}
            if seq==313:
                offered=ordered_cards(settled['screen_state']['cards'])
                exposed=[(bk.CARD_IDS[int(v[j+1])-1],int(v[j+2])) for j in range(322,706,6) if v[j]==1 and v[j+5]]
                assert offered==exposed
                features['card_offers']=offered
            if seq==314:
                selected=gb['screen_state']['cards'][0]
                assert settled['deck'][-1]['uuid']==selected['uuid']
                features['new_card_original_uuid']=selected['uuid']
        if seq in (324,334):
            ac=ga['combat_state'];v=f.state.vector
            orig_hp=[x['current_hp'] for x in ac['monsters']]
            sim_hp=[int(v[j+1]) for j in range(993,1253,52) if v[j]]
            checked=assert_group_post(ga,f,e._source._backend)
            raw_attack=gb['combat_state']['hand'][2] if seq==334 else gb['potions'][0]
            assert raw_attack['id']==('Dagger Spray' if seq==334 else 'Explosive Potion')
            features.update(original_post_hp=orig_hp,model_post_hp=sim_hp,object=raw_attack['id'],
                            confirmed_player_hp_energy_block_vulnerable=checked['player_hp_energy_block_vulnerable'],
                            confirmed_potions=checked['potion_belt'],confirmed_ordered_hand=checked['hand'],
                            original_uuid=raw_attack.get('uuid'))
            if sim_hp!=orig_hp:
                stop=dict(reason='AoE_effect_differs',sequence=i,original=orig_hp,model=sim_hp)
        if on_after is not None: on_after(seq,ga,e,s,f)
        acted.append(dict(before=seq,after=i,aid=aid,rid=rid,receipt_sha256=sha(receipt)))
        if seq in (268,269,270,279,312,313,314,316,324,334):
            notes.append(dict(before=seq,after=i,action=aid,result_page=f.page,**features))
        last=i
        if stop:break
    return dict(seed=SEED, R1_first_block=269, actions=len(acted),last_applied_original=last,stop=stop,
                only_original_confirmations=bridges,witnesses=notes,steps=acted,
                sources={str(p):sha(p) for p in (ARCHIVE/'raw.jsonl',ARCHIVE/'attempts.jsonl')})


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--combined',action='store_true', help='include the R2 chest/reward and death adapters')
    parser.add_argument('--through',type=int,default=335, help='last historical original sequence')
    opts=parser.parse_args()
    entry=candidate
    if opts.combined:
        from experiments.sa_calibration_round2.boss import session as entry
    r=run(entry,until=opts.through)
    output=('COMBINED' if opts.combined else 'REPLAY') + ('' if opts.through==335 else '_'+str(opts.through))
    (HERE/(output+'.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print(r['actions'],r['stop'],[b['original_input'] for b in r['only_original_confirmations']],
          [(v['before'],v['result_page']) for v in r['witnesses']])
