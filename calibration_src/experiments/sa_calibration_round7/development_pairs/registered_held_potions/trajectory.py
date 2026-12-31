"""Independently replay and compare every actual original action, including the actual terminal packet."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip,sys
from . import source,pairs,edition
from ..combined_hand_and_sear import campaign as runner,native_compare
from ..registered_event_followups.natural_original import audit,driver,proof
from ...background_native import potion_identity
from ...background_native.adjudicate import bind_native,canonical_power_names
from experiments.sa_calibration_round3.fresh import replay as view
from experiments.hand_binding_v3.hand_binding import Layout
from ...ordinary_pairs.horn import cards
from ...native_evidence.sleep import observation

def run(folder):
    dest=source.HERE/folder;io=source.campaign;r=io.read(dest/'RESULT.json');plan=io.read(dest/'PLAN.json')
    acts=pairs.records(dest/'ACTIONS.jsonl.gz');align=io.read(dest/'ALIGNMENT.json')
    wire=pairs.records(dest/'wire.jsonl.gz');packets={(x['session'],x['sequence']):x for x in pairs.records(dest/'packets.jsonl.gz')}
    assert [x['command'] for x in wire if x['command'].split()[0] not in ('state','ready','start')][:len(acts)]==[x['command'] for x in acts]
    assert r['plan']==io.sha(dest/'PLAN.json') and r['alignment']==io.sha(dest/'ALIGNMENT.json')
    with TemporaryDirectory() as temp:
        native=Path(temp)/'native.jsonl';native.write_bytes(gzip.decompress((dest/'native_oracle.jsonl.gz').read_bytes()));bind_native(acts,packets,[native],r['original_launch'])
    native_captures={r['data']['capture_id']:r['data']['pre'] for r in pairs.records(dest/'native_oracle.jsonl.gz') if r['kind']=='native_capture'}
    phases={};idx=0;hand_map=None;hand_checks=[];seen=Counter();groups=Counter();diffs=[];extra=[];physical=[]
    with runner.geometry.for_runtime(edition),runner.geometry.using(edition.interface_signature()):
        e,s,f=source.replay(edition,plan['job'],[]);check=native_compare.comparator(edition.interface_signature().metadata())
        def compare(snap,j):
            actual=potion_identity.canonical(snap,seen);g=dict(actual['raw']['game_state'])
            g['public_run_keys']=view.NATIVE[snap['session'],snap['sequence']]['public_run_keys']
            ph=observation(snap,native_captures,f)
            if ph:phases[j]=ph
            diff=check(e,f,actual);terms=set(view.original(actual))|{'terminal','won'}
            if g.get('combat_state') and f.state.vector[7]:
                original,model=native_compare.decoded(g,f,e);original=canonical_power_names(g,original)
                for k in ('draw_multiset','discard_multiset','exhaust_multiset','incoming','all_player_powers','all_living_monster_powers','corpse_powers'):
                    if k in original:
                        terms.add(k)
                        if original[k]!=model[k]:diff[k]=dict(original=original[k],model=model[k])
            groups.update(terms)
            if diff:diffs.append(dict(model=idx,native=j,screen=g['screen_type'],floor=g['floor'],fields=diff))
        for j,(r0,pos) in enumerate(zip(acts,align,strict=True)):
            snap=r0['before'];g=snap['raw']['game_state']
            assert pos['native_index']==r0['index']==j+1 and pos['model_before']==idx and pos['packet']==snap['raw_hash'] and pos['command']==r0['command']
            if pos['kind']=='presentation':
                assert j and driver.event_confirmation(g,plan['rows'][idx]['before'],acts[j-1]['before'])
                assert audit.holds(g)==audit.holds(r0['after']['raw']['game_state'])
                extra.append(dict(original=j+1,event=g['screen_state']['event_id'],command=r0['command'],model=idx));continue
            assert pos['kind']=='registered';compare(snap,j);aid=plan['rows'][idx]['action']
            assert f.supported_actions[aid]
            if g['screen_type']=='HAND_SELECT':
                layout=e._raw.hand_order;panel=g['screen_state'];hand=panel['hand'];sel=panel['selected']
                if hand_map is None:
                    assert not layout.selected
                    hand_map=dict(zip(layout.remaining,hand,strict=True))
                rank=Layout.from_ranks(tuple(map(int,f.state.vector[2684:2684+len(hand_map)])))
                assert (rank.remaining,rank.selected)==(layout.remaining,layout.selected)
                engine_cards=cards(e)[0];lookup=e._source._backend.CARD_IDS
                assert all((lookup[engine_cards[k][0]-1],engine_cards[k][2])==(c['id'],c['upgrades']) for k,c in hand_map.items())
                assert [hand_map[k]['uuid'] for k in layout.remaining]==pairs.ids(hand)
                assert [hand_map[k]['uuid'] for k in layout.selected]==pairs.ids(sel)
                hand_checks.append(dict(native=j,model=idx,hand=pairs.ids(hand),selected=pairs.ids(sel)))
                if aid==172:hand_map=None
            else:hand_map=None
            if r0['command'].startswith('r7hand '):physical.append(dict(original=j+1,model=idx+1,uuid=proof.checked(r0)))
            f=source.step(s,f,aid);idx+=1
        compare(acts[-1]['after'],len(acts));g=acts[-1]['after']['raw']['game_state']
        terminal=bool(g['screen_type']=='GAME_OVER' and f.done and not g['screen_state']['victory'] and g['current_hp']==int(f.state.vector[0])==0)
    assert idx==r['model_steps']
    if r['status']=='natural_terminal':assert terminal and idx==len(plan['rows']) and r['terminal']==acts[-1]['after']
    doc=dict(signature=edition.interface_signature().state_sha256,plan_signature=plan['signature'],original_receipt=io.sha(dest/'RESULT.json'),original=folder,
             models=idx,original_inputs=len(acts),terminal=terminal,exact_hand_receipts=physical,extra=extra,groups=dict(groups),
             controlled_hand_positions=hand_checks,lagavulin=phases,comparisons=sum(groups.values()),differences=diffs,first_raw=diffs[0] if diffs else None)
    io.write(source.HERE/f'TRAJECTORY_{folder}.json',doc);print(folder,idx,len(acts),terminal,doc['comparisons'],len(diffs),flush=True)
if __name__=='__main__':
    for k in sys.argv[1:]:run(k)
