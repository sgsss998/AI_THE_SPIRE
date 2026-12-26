"""Two public input adapters to the same occurrence tracker. No full-state or RNG access."""
from dataclasses import replace

from experiments.public_card_attributes_v3.attributes import Attributes, decode, project_native_hand_card
from .memory import Action, Card, Frame, need

def native_card(row):
    up=row['times_upgraded'] if 'times_upgraded' in row else row['upgrades']
    need(type(up) is int and up in (0,1),'unreviewed upgrade count')
    return Card(row['id'],bool(up))

def native_frame(capture):
    d=capture.payload
    observation=capture.evidence['capture_id']
    all_hand=tuple(native_card(r) for r in d['hand'])
    attrs=tuple(decode(project_native_hand_card(r,observation_id=observation,slot=i)['slots']) for i,r in enumerate(d['hand']))
    selected=tuple(native_card(c) for c in (d['selection'] or {}).get('selected',[]))
    pool=[]
    for value in d['draw_pile_unordered']:
        name,up=value.rsplit('|upgrade=',1)
        need(up in ('0','1'),'unreviewed public inventory token')
        pool.append(Card(name,up=='1'))
    return Frame(capture.evidence['native_session'],observation,all_hand,selected,tuple(sorted(pool)),
                 tuple(map(native_card,d['discard'])),tuple(map(native_card,d['exhaust'])),attrs,d['turn'],
                 not d['relics'] and not d['player']['powers'])

def native_action(rows, before, after, *, mechanism=None):
    """Require independent native callback names, selected UI position, committed public effects and draws."""
    by={}
    for r in rows:
        by.setdefault(r['kind'],[]).append(r['data'])
    reviewed={'native_state','native_capture','native_card_use_callback','native_card_invoked',
              'native_choice_consumed','native_control_consumed','native_public_placement_selected',
              'native_public_deck_inserted','native_public_placement_returned','native_public_card_drawn',
              'native_public_memory','native_post_draw_published'}
    need(not set(by)-reviewed,'unclassified native effect witness in action interval')
    need(all(e.get('kind') in ('selection_confirmed','place_top','place_bottom','draw_committed')
             for e in by.get('native_public_memory',[])),'unclassified legacy public memory event')
    invoked=by.get('native_card_invoked',[])
    chosen=by.get('native_choice_consumed',[])
    control=by.get('native_control_consumed',[])
    need(len(invoked)+len(chosen)+len(control)<=1,'multiple native inputs in a single transition')
    if invoked:
        d=invoked[0]
        i=d['hand_position']['index']
        need(type(i) is int and 0<=i<len(before.hand) and before.hand[i]==native_card(d['card']),'invoked card/position mismatch')
        name=before.hand[i].name
        op=Action('cast' if name in ('Setup','Forethought') else 'backflip' if name=='Backflip' else 'play',i)
    elif chosen:
        d=chosen[0]
        i=d['choice_position']['index']
        need(d['consumed'] is True and type(i) is int and 0<=i<len(before.hand)
             and before.hand[i]==native_card(d['card']),'unproved native selection')
        op=Action('pick',i)
    elif control:
        d=control[0]
        need(d['consumed'] is True and d['control'] in ('confirm','end'),'unreviewed native control')
        op=Action(d['control'])
    else:
        need(not set(by)-{'native_state','native_capture'},'unclassified native input absence')
        op=Action('observe')
    placed=by.get('native_public_deck_inserted',[])
    selected=by.get('native_public_placement_selected',[])
    returned=by.get('native_public_placement_returned',[])
    if op.kind=='confirm':
        need(mechanism in ('Setup','Forethought') and len(placed)==len(selected)==len(returned)==len(before.chosen)
             and tuple(map(native_card,control[0]['selected_cards']))==before.chosen,'incomplete placement witnesses')
        for i,(s,p,q,key) in enumerate(zip(selected,placed,returned,before.chosen)):
            need(s['scope_id']==p['scope_id']==q['scope_id'] and all(x['mechanism']==mechanism and native_card(x['card'])==key
                for x in (s,p,q)) and p['consumed'] is True and p['destination']=='player.drawPile'
                and p['insertion_side']==('top' if mechanism=='Setup' else 'bottom') and q['returned_normally'] is True
                and p['draw_count_before']==len(before.draw)+i and p['draw_count_after']==len(before.draw)+i+1,
                'actual native insert/return mismatch')
    else:
        need(not (placed or selected or returned),'unexpected public placement witnesses')
    draws=by.get('native_public_card_drawn',[])
    published=by.get('native_post_draw_published',[])
    if published:
        need(len(published)==len(draws) and all(p['draw_scope_present'] is True and p['scope_id']==d['scope_id']
             and p['draw_ordinal_within_call']==d['draw_ordinal_within_call'] and native_card(p['card'])==native_card(d['card'])
             for p,d in zip(published,draws)),'post-draw notifications disagree with public drawn cards')
    if op.kind in ('backflip','end'):
        n=len(after.hand) if op.kind=='end' else len(after.hand)-(len(before.hand)-1)
        need(len(draws)==n,'incomplete draw public witnesses')
        for j,d in enumerate(draws,len(after.hand)-n):
            need(d['consumed'] is True and d['same_added_and_removed_object'] is True and d['removed_still_in_draw'] is False
                 and native_card(d['card'])==native_card(d['removed_card'])==after.hand[j]
                 and d['hand_position_after_remove']['index']==j and d['draw_count_after_remove']==d['draw_count_before_remove']-1,
                 'draw did not arrive in the observed hand position')
        op=replace(op,draw_counts=tuple(d['draw_count_before_remove'] for d in draws))
    else:
        need(not draws,'unexpected public draw effects')
    return op

def sim_frame(client, env, probe, stream):
    """Raw C++ hand/source positions are read from the public OBS4/selected rows only."""
    packet=probe.inspect_env(env)
    return sim_frame_from_packet(client,packet,stream),packet

def sim_frame_from_packet(client, packet, stream):
    """Accept an existing source-bound probe capture without querying the engine again."""
    need(packet['schema']=='silent-public-probe-v2' and packet['backend_observation_version']==4
         and packet['frame']['in_battle'] is True,'unexpected simulator combat packet')
    base=packet['base1761']
    def pile(name):
        off,rows,width=client.OBS_LAYOUT[name]
        return tuple(Card(client.CARD_IDS[int(base[off+i*width])-1],bool(base[off+i*width+1]))
                     for i in range(rows) if base[off+i*width]!=0)
    raw=pile('hand')
    s=packet['selection']
    if s['task_name']=='FORETHOUGHT_MANY':
        selected=tuple(s['selected_original_slots_in_order'])
        order=s['candidate_hand_display_order']
        need(sorted(order)==list(range(len(raw))) and len(set(selected))==len(selected) and set(selected)<=set(order),
             'invalid public hand permutation')
        hand=tuple(raw[i] for i in order if i not in selected)
        chosen=tuple(raw[i] for i in selected)
    else:
        hand,chosen=raw,()
    # OBS4 raw cost_for_turn can still say "2" while a free Dash displays "0".
    # Preserve unknown displayed fee until a reviewed renderer exists on this side.
    baseoff,_,width=client.OBS_LAYOUT['player']
    reviewed=packet['counts']['relics']==0 and not any(base[baseoff+client.N_PLAYER_BASE:baseoff+width])
    result=Frame(stream,f'{stream}:{packet["frame"]["engine_steps"]}',hand,chosen,tuple(sorted(pile('draw'))),
                 pile('discard'),pile('exhaust'),tuple(Attributes() for c in hand),packet['frame']['turn'],reviewed)
    return result

def sim_action(before, packet, after, action146):
    return sim_action_from_fields(before,packet['selection'],packet['mask146'],action146)

def sim_action_from_fields(before,selection,mask,action146):
    need(type(action146) is int and 0<=action146<146 and mask[action146]==1,'unavailable simulator action')
    if action146<50:
        row=action146//5
        need(row<len(before.hand) and not selection['combat_select_active'],'play from nonordinary frame')
        name=before.hand[row].name
        return Action('cast' if name in ('Setup','Forethought') else 'backflip' if name=='Backflip' else 'play',row)
    if action146==80:
        return Action('end')
    if action146==145 and selection['task_name']=='FORETHOUGHT_MANY':
        return Action('confirm')
    slot=action146-81
    need(slot>=0,'unsupported action')
    if selection['task_name'] in ('SETUP','FORETHOUGHT'):
        return Action('pick_and_commit',slot)
    need(selection['task_name']=='FORETHOUGHT_MANY','other choice effects not supported')
    selected=selection['selected_original_slots_in_order']
    if slot in selected:
        return Action('undo',selected.index(slot))
    remaining=[i for i in selection['candidate_hand_display_order'] if i not in selected]
    return Action('pick',remaining.index(slot))
