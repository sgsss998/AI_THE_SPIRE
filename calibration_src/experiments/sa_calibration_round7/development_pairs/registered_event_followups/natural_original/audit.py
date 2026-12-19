"""Replay each original input with explicit correspondence, retaining presentation-only transitions."""
from collections import Counter
import gzip,json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round3.fresh import replay as view
from ...combined_hand_and_sear import native_compare
from ...following_combat.capture import replay,step,legal
from ....background_native import potion_identity
from ....background_native.adjudicate import bind_native,canonical_power_names
from ....ordinary_pairs.horn import cards
from experiments.hand_binding_v3.hand_binding import Layout
from .driver import event_confirmation
from .proof import checked as check_hand
from .plan import HERE,io,edition,campaign


def readlines(path):
    return list(map(json.loads,gzip.open(path,'rt')))


def holds(game):
    return dict(hp=game['current_hp'],max_hp=game['max_hp'],gold=game['gold'],floor=game['floor'],
                deck=[(c['id'],c['uuid'],c['upgrades']) for c in game['deck']],belt=[x['id'] for x in game['potions']],
                relics=[(r['id'],r.get('counter')) for r in game['relics']])


def run(index,tag):
    path=HERE/f'{index}-{tag}';result=io.read(path/'RESULT.json');plan=io.read(path/'PLAN.json')
    assert result['plan']==io.sha(path/'PLAN.json') and result['alignment']==io.sha(path/'ALIGNMENT.json')
    assert plan['signature']==edition.interface_signature().state_sha256
    assert all(io.sha(path/k)==v for k,v in result['files'].items())
    raw=readlines(path/'ACTIONS.jsonl.gz');ids=io.read(path/'ALIGNMENT.json');inputs=readlines(path/'wire.jsonl.gz')
    assert [r['command'] for r in inputs if r['command'].split()[0] not in ('state','ready','start')][:len(raw)]==[r['command'] for r in raw]
    assert len(ids)>=len(raw)==result['inputs'];packets={(r['session'],r['sequence']):r for r in readlines(path/'packets.jsonl.gz')}
    with TemporaryDirectory() as temp:
        stream=Path(temp)/'native';stream.write_bytes(gzip.decompress((path/'native_oracle.jsonl.gz').read_bytes()))
        bind_native(raw,packets,[stream],result['original_launch'])
    mismatches=[];groups=Counter();positions=[];physical=[];bridges=[];hand_order=[];smith=[];index=0;checked_selected=0;seen=Counter();hand_base=None
    with campaign.geometry.for_runtime(edition),campaign.geometry.using(edition.interface_signature()):
        engine,session,frame=replay(edition,plan['job'],[]);check=native_compare.comparator(edition.interface_signature().metadata())
        def compare(snap,ordinal):
            actual=potion_identity.canonical(snap,seen);g=dict(actual['raw']['game_state'])
            witness=view.NATIVE[snap['session'],snap['sequence']];g['public_run_keys']=witness['public_run_keys']
            diff=check(engine,frame,actual);measured=set(view.original(actual))|{'terminal','won'}
            if g.get('combat_state') and frame.state.vector[7]:
                original,model=native_compare.decoded(g,frame,engine);original=canonical_power_names(g,original)
                for name in ('draw_multiset','discard_multiset','exhaust_multiset','incoming','all_player_powers','all_living_monster_powers','corpse_powers'):
                    if name in original:
                        measured.add(name)
                        if original[name]!=model[name]:diff[name]=dict(original=original[name],model=model[name])
            groups.update(measured)
            if diff:mismatches.append(dict(native_after=ordinal,model_after=index,floor=g['floor'],ui=g['screen_type'],fields=diff))
        for j,r in enumerate(raw):
            align=ids[j];snap=r['before'];game=snap['raw']['game_state'];after=r['after']['raw']['game_state']
            assert j+1==r['index']==align['native_index'] and align['model_before']==index and align['packet']==snap['raw_hash'] and align['command']==r['command']
            if align['kind']=='presentation':
                assert j>0 and ids[j-1]['kind']=='registered' and raw[j-1]['after']['raw_hash']==snap['raw_hash']
                assert event_confirmation(game,plan['rows'][index]['before'],raw[j-1]['before']) and r['command']=='choose 0' and after['screen_type']=='MAP'
                assert holds(game)==holds(after)
                bridges.append(dict(native_input=j+1,model_after=index,command=r['command'],before=game['screen_state'],after_screen=after['screen_type'],unchanged=holds(game)))
                continue
            compare(snap,j)
            a=plan['rows'][index]['action'];assert a in legal(frame)
            if game['screen_type']=='HAND_SELECT':
                order=engine._raw.hand_order;h=game['screen_state']
                uuids=lambda rows:[v['uuid'] for v in rows]
                if hand_base is None:
                    assert not order.selected
                    hand_base={slot:c for slot,c in zip(order.remaining,h['hand'],strict=True)}
                ranks=tuple(int(x) for x in frame.state.vector[2684:2684+len(hand_base)])
                layout=Layout.from_ranks(ranks)
                assert (layout.remaining,layout.selected)==(order.remaining,order.selected)
                assert hand_base and [hand_base[k]['uuid'] for k in order.remaining]==uuids(h['hand'])
                assert [hand_base[k]['uuid'] for k in order.selected]==uuids(h['selected'])
                kernel=cards(engine)[0];names=engine._source._backend.CARD_IDS
                assert len(kernel)==len(hand_base) and all((names[kernel[k][0]-1],kernel[k][2])==(v['id'],v['upgrades']) for k,v in hand_base.items())
                hand_order.append(dict(native_input=j+1,model_input=index+1,encoded_ranks=ranks,physical_hand=uuids(h['hand']),physical_selected=uuids(h['selected']),
                    remaining_positions=list(layout.remaining),selected_positions=list(layout.selected)))
                command=r['command'];parts=command.split()
                if parts[0]=='r7hand':
                    op,slot,uid=parts[1:];slot=int(slot);key=r['hand_receipt']
                    assert a==(110+slot if op=='replace' else 179+slot) and key['type']==op and key['target_uuid']==uid
                    assert uid==(h['hand'] if op=='replace' else h['selected'])[slot]['uuid']
                    assert check_hand(r)==uid
                    physical.append(dict(native_input=j+1,model_input=index+1,**key))
                elif command.startswith('key CARD_'):
                    assert int(parts[1].split('_')[1])==a-109 and r['hand_receipt']['selected']==h['hand'][a-110]['uuid']
                elif a==172:assert command=='key CONFIRM' and r['hand_receipt']['confirmed']==uuids(h['selected'])
                else:raise ValueError(('unverified hand input',r['command'],a))
                checked_selected+=1
                if a==172:hand_base=None
            else:hand_base=None
            if game['screen_type']=='EVENT' and game['screen_state'].get('event_id')=='Big Fish':
                pre,post=holds(game),holds(after)
                if r['command']=='choose 2':
                    assert game['choice_list']==['banana','donut','box']
                    assert post['relics'][:-1]==pre['relics'] and post['relics'][-1][0]=='Potion Belt'
                    assert post['belt']==pre['belt']+['Potion Slot']*2
                    assert post['deck'][:-1]==pre['deck'] and post['deck'][-1][0]=='Regret'
                    assert post['deck'][-1][1] not in {c[1] for c in pre['deck']}
                    assert all(pre[k]==post[k] for k in ('hp','max_hp','gold','floor'))
                elif r['command']=='choose 0':
                    assert game['choice_list']==['leave'] and pre==post
                else:raise AssertionError(('unexpected registered Big Fish action',r['command']))
                positions.append(dict(native_input=j+1,model_input=index+1,command=r['command'],before=pre,after=post,
                                      after_screen=after['screen_type'],options=game.get('choice_list')))
            if game['screen_type']=='GRID' and game['room_type']=='RestRoom' and game['screen_state'].get('for_upgrade'):
                before=game['screen_state'];grid=after['screen_state'];deck=holds(game)['deck'];assert holds(after)['deck']==deck
                ident=lambda rows:[(c['uuid'],c['id'],c['upgrades']) for c in rows]
                if r['command']=='key CANCEL':
                    assert a==173 and before['confirm_up'] and not grid['confirm_up'] and not grid['selected_cards']
                    assert r['grid_receipt']['kind']=='cancel_upgrade_preview' and ident(before['cards'])==ident(grid['cards'])
                elif r['command']=='cancel':assert a==173 and not before['confirm_up'] and after['screen_type']=='REST'
                elif r['command'].startswith('choose '):
                    slot=int(r['command'].split()[1]); assert not before['confirm_up'] and grid['confirm_up']
                    assert ident(before['cards'])==ident(grid['cards']) and before['cards'][slot]['uuid'] in {c[1] for c in deck}
                smith.append(dict(native_input=j+1,model_input=index+1,command=r['command'],after_screen=after['screen_type'],
                    candidate=before['cards'][slot]['uuid'] if r['command'].startswith('choose ') else None,all_original_uuids=[x[1] for x in deck]))
            frame=step(session,frame,a);index+=1
        compare(raw[-1]['after'],len(raw))
        winner=raw[-1]['after']['raw']['game_state']
        natural=winner['screen_type']=='GAME_OVER' and frame.done and not winner['screen_state']['victory'] and frame.state.vector[0]==winner['current_hp']==0
    assert index==result['model_steps']
    if result['status']=='natural_terminal':assert natural and index==len(plan['rows']) and result['terminal']==raw[-1]['after']
    data=dict(original=io.sha(path/'RESULT.json'),signature=plan['signature'],original_inputs=len(raw),mapped_model_inputs=index,natural=bool(natural),
              terminal_floor=winner['floor'],terminal_hp=winner['current_hp'],extra=bridges,physical_hand_changes=physical,checked_hand_decisions=checked_selected,hand_order=hand_order,
              big_fish=positions,smith=smith,groups=dict(groups),total_groups=sum(groups.values()),raw_differences=mismatches,first_raw=mismatches[0] if mismatches else None)
    io.write(path/'AUDIT.json',data);print(len(raw),index,natural,len(bridges),len(physical),data['total_groups'],len(mismatches),flush=True)


if __name__=='__main__':run(int(sys.argv[1]),sys.argv[2])
