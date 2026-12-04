"""Exercise all 4,915 checked fields against actual fixed public states, including the five new per-enemy timers."""
from collections import Counter
from hashlib import sha256
import json
from ...registered_exploder_timer import edition as timer_parent
from ..corpse_observation import candidate as departed
from .. import arena,native_detail,native_board_checks
from ....deep_state.natural import run as natural
from . import adjudicate,compare


def run():
    edition=departed.wrap(timer_parent);engine=edition.make_engine();session=edition.make_session(engine)
    f=session.reset(compare.SEED,ascension=20,final_act=True);i=0;counts=Counter();forms=Counter();issues=[];clock_frames=[]
    route=json.loads((arena.HERE/'ACT4_FURTHEST.json').read_bytes());checked=0
    for tag,step,game in compare.raw_frames(True):
        while i<step:f=natural.step(session,f,route['actions'][i]);i+=1
        assert len(f.state.vector)==3657 and len(f.supported_actions)==224
        tests=native_detail.receipt(engine,f,game);tests.update(native_board_checks.checks(engine,f,game))
        actors=game.get('combat_state',{}).get('monsters',[])
        if 'all_living_monster_powers' in tests:
            orig,model=tests['all_living_monster_powers'];enabled=[(j,m) for j,m in enumerate(actors) if m['current_hp']>0 and not m['is_gone']]
            for (slot,m),power in zip(enabled,model,strict=True):
                if m['id']=='Exploder':
                    timer=int(f.state.vector[3652+slot]);assert 1<=timer<=3
                    power['explosive']=timer;clock_frames.append([step,slot,timer])
        for name,(orig,model) in tests.items():
            checked+=1
            if orig==model:counts['exact_after_reading_existing_and_new_fields']+=1;continue
            if name=='incoming' and len(orig)==len(model)==len(actors) and all(a==b or m['intent']=='DEBUG' and m.get('move_adjusted_damage')==-1 for a,b,m in zip(orig,model,actors,strict=True)):
                counts['original_initial_HUD_unavailable']+=1;continue
            row=dict(step=step,floor=game['floor'],field=name,original=orig,model=model)
            why=adjudicate.field_status(row,game,f.state.vector)
            if why in ('same_physical_potion_ID_and_display_name','same_monster_status_semantics_or_dedicated_facing','original_command_bridge_skipped_native_turn_ordinary_click_matches_S'):
                forms[why]+=1
            else:issues.append(dict(**row,classification=why))
    assert i==837 and f.done and f.state.vector[:5]==(31,66,74,56,4)
    result=dict(ordinary_original_seed=compare.SEED,original_raw_sha256=sha256((arena.HERE/'original-inputs-991784430-uninterrupted.jsonl.raw.gz').read_bytes()).hexdigest(),
                parent=timer_parent.interface_signature().state_sha256,signature=edition.interface_signature().state_sha256,dimensions=[3657,224],
                public_actions=837,attempted_field_groups=checked,result_counts=dict(counts),semantic_explanations=dict(forms),originally_missing_timer_frames=clock_frames,
                remaining=issues,terminal={'hp':31,'max_hp':66,'gold':74,'won':True})
    (compare.HERE/'CORRECTED.json').write_text(json.dumps(result,indent=2)+'\n');print(checked,dict(counts),dict(forms),len(issues),len(clock_frames),flush=True)
    assert checked==4915 and not issues and len(clock_frames)==14


if __name__=='__main__':run()
