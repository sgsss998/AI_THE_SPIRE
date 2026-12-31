"""Replay archived public requests through the natural seed and measure original discrepancies to death."""
from collections import Counter
from pathlib import Path

from experiments.sa_calibration_round1.fidelity.boss import check as anchor
from experiments.sa_calibration_round2.boss.verify_opening import CASES, read_case, receipt, sha
from experiments.sa_calibration_round3.fresh import replay as view
from experiments.sa_calibration_round6.reference import write
from ..combat_edges.residual.boss_prefix import current_map_alignment
from ..shop.verify import boss_entry
from ..wall.verify import step,legal
from . import deep_candidate

HERE=Path(__file__).resolve().parent


class BossMap:
    """Original exposes one boss control and no ordinary map columns."""
    def route_columns(self,**kw):
        return ()


def alignment(snap,frame,engine,session):
    boss=boss_entry(frame,engine,snap)
    projection=BossMap() if boss else session
    data=current_map_alignment(snap['raw'],frame,engine,projection)
    if boss:
        data['bound_boss_entry']=boss
    return data


def detailed(snap,frame,engine):
    g=snap['raw']['game_state']
    view.NATIVE[(snap['session'],snap['sequence'])]={'public_run_keys':g['public_run_keys']}
    original=view.original(snap);model=view.model(frame,engine)
    # CommunicationMod uses localized names. The stable IDs survive localization.
    original['relics']=[[view.norm(x['id']),x['counter']] for x in g['relics']]
    original['potions']=[view.norm(x['id']) if x['id']!='Potion Slot' else None for x in g['potions']]
    for item,r in zip(original.get('rewards',[]),g['screen_state'].get('rewards',[])):
        key={'RELIC':'relic','SAPPHIRE_KEY':'link','POTION':'potion'}.get(item[0])
        if key:item[1]=view.norm(r[key]['id'])
    if boss_entry(frame,engine,snap):model['next_x']=[]
    if g['screen_type']=='GAME_OVER' and frame.done:model['page']=original['page']
    if g['screen_type']=='MAP' and g.get('floor')==0 and original.get('map_xy',[0,-1])[1]==model['map_xy'][1]==-1:
        model['map_xy']=original['map_xy']
    return {k:[v,model.get(k)] for k,v in original.items() if v!=model.get(k)}


def run(case,runtime=deep_candidate,discard_test=None):
    folder,seed,boss_entrance=case
    raw,attempts=read_case(folder,seed)
    e=runtime.make_engine();s=runtime.make_session(e);f=s.reset(seed,ascension=20,final_act=True)
    inputs=[];bridges=[];bad=[];first=None;boss_count=0;checks=[];table=Counter();stop=None;terminal=None
    for seq,snap in sorted(raw.items()):
        g=snap['raw']['game_state']
        if seq not in attempts and g['screen_type']!='GAME_OVER':continue
        if seq in attempts and attempts[seq]['kind']=='query':continue
        d=attempts.get(seq,{})
        if g.get('screen_type')=='GAME_OVER' and not seq>=boss_entrance:continue
        old=anchor.public(snap['raw']);pred=anchor.simulated(f,e)
        diff={k:[val,pred.get(k)] for k,val in old.items() if pred.get(k)!=val}
        if snap['raw'].get('game_state',{}).get('public_run_keys',{}).get('available'):
            extra=detailed(snap,f,e)
        else:extra={'original_run_keys_absent':True}
        if extra:
            bad.append(dict(sequence=seq,fields=extra))
            table.update(extra.keys())
        checked=dict(sequence=seq,raw=snap['raw_hash'],floor=g['floor'],screen=g['screen_type'],model_page=f.page)
        checks.append(checked)
        if discard_test is not None and f.page=='MUSHROOMS_FIGHT_CONFIRM':
            native_g=raw[seq+1]['raw']['game_state']
            b=dict(before=list(f.state.vector[17:19]),native_confirm=[(x['id'],x['can_use'],x['can_discard']) for x in g['potions']],
                   native_battle=[(x['id'],x['can_use'],x['can_discard']) for x in native_g['potions']],actions=legal(f))
            f=step(s,f,discard_test);b['after_discard']=list(f.state.vector[17:19]);b['confirmed']=list(step(s,f,110).state.vector[17:19])
            return b
        if g['screen_type']=='GAME_OVER':
            terminal=dict(sequence=seq,game_over=f.done,original_hp=g['current_hp'],sim_hp=int(f.state.vector[0]),original_gold=g['gold'],
                          sim_gold=int(f.state.vector[2]),original_victory=g['screen_state']['victory'],sim_victory=bool(e._source._env.won),floor=g['floor'],
                          raw_sha256=snap['raw_hash'],differences=diff)
            break
        aid=d['action_id']
        if diff:
            first=first or dict(sequence=seq,differences=diff)
            unique=(g['screen_type']=='REST' and g['room_phase']=='COMPLETE' and d['command']=='proceed') or (
                g['screen_type']=='EVENT' and g.get('choice_list')==['离开'] and d['command']=='choose 0')
            if set(diff)=={'screen'} and unique and f.state.vector[6]==5 and raw[seq+1]['raw']['game_state']['screen_type']=='MAP':
                aligned=alignment(raw[seq+1],f,e,s)
                control=[x for x in g['potions'] if x['can_use'] or x['can_discard']]
                linked=receipt(folder,raw,d,seq)
                native_potions={105+i for i,p in enumerate(g['potions']) if p['can_discard']} | {70+i for i,p in enumerate(g['potions']) if p['can_use']}
                model_potions={a for a in legal(f) if 70<=a<110}
                potion_alignment={'retail':sorted(native_potions),'simulator':sorted(model_potions),'equal':native_potions==model_potions}
                if not aligned['differences']:
                    bridges.append(dict(sequence=seq,command=d['command'],alignment=aligned,dispatch=linked,retail_potion_controls=control,alternative_potion_actions=potion_alignment))
                    continue
            stop=dict(sequence=seq,reason='public_state_difference',fields=diff,model=f.page,action=aid,available=legal(f));break
        if aid not in legal(f):
            stop=dict(sequence=seq,reason='missing_native_input',model=f.page,action=aid,available=legal(f));break
        linked=receipt(folder,raw,d,seq)
        if seq>=boss_entrance:boss_count+=1
        inputs.append(linked)
        f=step(s,f,aid)
    return dict(seed=seed,archive_sha256={k:sha(folder/k) for k in ('raw.jsonl','attempts.jsonl')},steps=len(inputs),boss_inputs=boss_count,
                bridges=bridges,first_screen_or_state=first,stop=stop,terminal=terminal,inputs=inputs,checked=checks,
                detailed_differences=bad,detailed_difference_counts=dict(table))


if __name__=='__main__':
    result=run(CASES[1])
    write(HERE/'BOSS_ROUTE.json',result)
    print(result['steps'],result['boss_inputs'],result['stop'],result['terminal'],result['detailed_difference_counts'])
