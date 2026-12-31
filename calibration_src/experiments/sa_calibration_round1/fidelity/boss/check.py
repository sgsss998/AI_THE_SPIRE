"""Locate genuine historical boss inputs and attempt their unmodified R1 seed prefix."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'src'),str(ROOT/'build'),str(ROOT)]
from experiments.sa_calibration_round1 import release


def digest(path):return sha256(path.read_bytes()).hexdigest()


def public(raw):
    g=raw['game_state']; c=g.get('combat_state'); values={k:g[k] for k in ('current_hp','max_hp','gold','floor','act','ascension_level')}
    screen={'EVENT':'event','GRID':'grid','MAP':'map','REST':'rest','COMBAT_REWARD':'rewards','CARD_REWARD':'card_reward','BOSS_REWARD':'boss_rewards','SHOP':'shop','CHEST':'treasure'}.get(g['screen_type'])
    if c:screen='combat'
    if screen:values['screen']=screen
    if c:
        values.update(energy=c['player']['energy'],block=c['player']['block'],turn=c['turn'],
                      hand=[[x['id'],bool(x['upgrades'])] for x in c['hand']],
                      selected_hand=[[x['id'],bool(x['upgrades'])] for x in g.get('screen_state',{}).get('selected',[])] if g['screen_type']=='HAND_SELECT' else [])
    return values


def simulated(frame,engine):
    v=frame.state.vector
    values=dict(zip(('current_hp','max_hp','gold','floor','act','ascension_level'),v[:6]))
    values['screen']={1:'event',2:'rewards',3:'boss_rewards',4:'grid',5:'map',6:'treasure',7:'rest',8:'shop',9:'combat',10:'card_reward'}.get(int(v[6]),'unknown')
    if v[7]:
        values.update(energy=v[901],block=v[900],turn=v[902]+1,
                      hand=[[engine._source._backend.CARD_IDS[int(v[i])-1],bool(v[i+1])] for i in range(1253,1313,6) if v[i] and not v[i+5]],
                      selected_hand=[[engine._source._backend.CARD_IDS[int(v[i])-1],bool(v[i+1])] for i in range(1253,1313,6) if v[i] and v[i+5]])
    return values


def boss_summary(raw):
    g=raw['game_state'];c=g['combat_state']
    return dict(seed=g['seed'],floor=g['floor'],room_type=g['room_type'],player=c['player'],
                monsters=c['monsters'],hand=[[x['id'],x['upgrades']] for x in c['hand']],turn=c['turn'])


def norm(value):return ''.join(c.lower() for c in value if c.isalnum())


def map_alignment(raw,frame,engine,session):
    g=raw['game_state'];v=frame.state.vector;b=engine._source._backend
    assert g['screen_type']=='MAP' and v[6]==5
    keys=g['public_run_keys'];assert keys['available']
    node=g['screen_state']['current_node']
    before=dict(seed=g['seed'],floor=g['floor'],act=g['act'],ascension=g['ascension_level'],
                map_xy=[node['x'],node['y']],keys=[keys['ruby'],keys['emerald'],keys['sapphire']],
                hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],
                permanent_deck=[[c['id'],bool(c['upgrades'])] for c in g['deck']],
                relics=[[norm(r['id']),r['counter']] for r in g['relics']],
                potion_capacity=len(g['potions']),potions=[norm(p['id']) for p in g['potions']],
                page='MAP',next_route_columns=[n['x'] for n in g['screen_state']['next_nodes']])
    after=dict(seed=engine._source._env.seed,floor=int(v[3]),act=int(v[4]),ascension=int(v[5]),
               map_xy=list(map(int,v[10:12])),keys=list(map(bool,v[12:15])),hp=int(v[0]),max_hp=int(v[1]),gold=int(v[2]),
               permanent_deck=[[b.CARD_IDS[int(v[i])-1],bool(v[i+1])] for i in range(706,898,2) if v[i]],
               relics=[[norm(b.RELIC_NAMES[int(v[i])-1]),int(v[i+1])-1] for i in range(32,112,2) if v[i]],
               potion_capacity=int(v[16]),potions=[norm(b.POTION_NAMES[int(n)-1]) if n else 'potionslot' for n in v[17:17+int(v[16])]],
               page='MAP',next_route_columns=list(session.route_columns(frame_id=frame.frame_id)))
    return dict(retail=before,simulator=after,differences={k:dict(retail=x,simulator=after[k]) for k,x in before.items() if x!=after[k]})


def check(directory,seed):
    rawfile,attemptfile=directory/'raw.jsonl',directory/'attempts.jsonl'
    raw={d['sequence']:d for d in map(json.loads,rawfile.open()) if d.get('raw',{}).get('game_state',{}).get('seed')==seed}
    selected=[]
    for line_number,line in enumerate(attemptfile.open(),1):
        d=json.loads(line);before=d.get('before') or {}
        if d['event']=='dispatch_intent' and before.get('sequence') in raw:
            assert before['raw_hash']==raw[before['sequence']]['raw_hash']
            selected.append(dict(d,line_number=line_number))
    boss=[d for d in selected if d['before']['raw'].get('game_state',{}).get('room_type')=='MonsterRoomBoss'
          and d['before']['raw']['game_state'].get('combat_state') and d['kind']=='policy'
          and d['before']['raw']['game_state']['screen_type']!='GAME_OVER'
          and d['before']['raw']['game_state']['current_hp']>0]
    evidence=[]
    for d in boss[:12]:
        seq=d['before']['sequence'];after=raw.get(seq+1)
        evidence.append(dict(sequence=seq,attempt_line=d['line_number'],action_id=d['action_id'],command=d['command'],
                             request_id=d['request_id'],before=boss_summary(d['before']['raw']),
                             after_sequence=seq+1 if after else None,
                             after_request_matches=bool(after and after['pending_request_id_at_receipt']==d['request_id']),
                             after=None if not after or not after['raw']['game_state'].get('combat_state') else boss_summary(after['raw'])))
    engine=release.make_engine();session=release.make_session(engine)
    frame=session.reset(seed,ascension=20,final_act=True)
    played=[];observations=[];stop=None;boss_replayed=0;strict_first=None;bridges=[]
    for d in selected:
        if d['kind']=='query':continue
        seq=d['before']['sequence'];aid=d['action_id']
        row=dict(sequence=seq,attempt_line=d['line_number'],command=d['command'],action_id=aid,
                 simulator_page=frame.page,supported=[i for i,b in enumerate(frame.supported_actions) if b],gaps=list(frame.action_gaps))
        if aid is None:
            stop=dict(kind='non_policy_native_command',**row);break
        old=public(d['before']['raw']);new=simulated(frame,engine)
        differences={k:dict(retail=v,simulator=new.get(k)) for k,v in old.items() if new.get(k)!=v}
        row.update(retail=old,simulator=new,differences=differences)
        observations.append(row)
        if differences:
            if strict_first is None:strict_first=dict(kind='public_initial_or_prefix_mismatch',**row)
            g=d['before']['raw']['game_state'];after=raw.get(seq+1)
            unique=(g['screen_type']=='REST' and g['room_phase']=='COMPLETE' and d['command']=='proceed') or (
                g['screen_type']=='EVENT' and g.get('choice_list')==['离开'] and d['command']=='choose 0')
            if set(differences)=={'screen'} and unique and frame.state.vector[6]==5 and after and after['raw']['game_state']['screen_type']=='MAP':
                aligned=map_alignment(after['raw'],frame,engine,session)
                receipt_path=directory/'results'/f"{d['request_id']}.json"
                receipt=json.loads(receipt_path.read_bytes())
                receipt_matches=(receipt['status']=='observed_transition' and receipt['before']['raw_hash']==d['before']['raw_hash']
                                 and receipt['after']['raw_hash']==after['raw_hash'] and after['pending_request_id_at_receipt']==d['request_id'])
                bridge=dict(original_before_sequence=seq,original_after_sequence=seq+1,command=d['command'],
                            simulator_actions_consumed=0,receipt_sha256=digest(receipt_path),receipt_matches=receipt_matches,
                            alignment=aligned)
                if receipt_matches and not aligned['differences']:
                    bridges.append(bridge)
                    continue
                row['attempted_confirmation_alignment']=bridge
            stop=dict(kind='public_initial_or_prefix_mismatch',**row);break
        if not any(frame.supported_actions) or not frame.supported_actions[aid]:
            stop=dict(kind='unavailable_archived_action',**row);break
        frame=session.step(aid,frame_id=frame.frame_id,action_version=frame.action_version)
        played.append(aid)
        if d in boss:boss_replayed+=1
        if boss_replayed>=8:break
    return dict(seed=seed,source=str(directory),source_sha256={'raw.jsonl':digest(rawfile),'attempts.jsonl':digest(attemptfile)},
                historical_boss_actions=len(boss),boss_examples=evidence,
                replayed_prefix_actions=played,replayed_boss_actions=boss_replayed,
                strict_first_difference=strict_first,segmented_confirmation_bridges=bridges,
                prefix_observations=observations,stop=stop,
                evidence_boundary='Existing CommunicationMod observations and dispatch linkage only; not a new independent native-oracle capture. No initial-state injection or bypass of unsupported R1 actions.')


def main():
    source=ROOT.parent/'AI_THE_SPIRE_实机验证/20261115_SA验收'
    inputs=[(source/'bridge/sessions/526ddf2a-7a2a-430d-9065-9d94dcadc041',54072728),
            (source/'next_iteration/live_v6/bridge/sessions/074e5f91-3e75-4060-8c12-2c05d14ec03d',54073952)]
    start=release.interface_signature().metadata()
    results=[check(path,seed) for path,seed in inputs]
    assert release.interface_signature().metadata()==start
    out=HERE/f"run_{datetime.now(ZoneInfo('Asia/Shanghai')):%Y%m%d_%H%M%S_%f}"
    out.mkdir()
    result=dict(interface=start,checked_at=datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(),
                checker_sha256=digest(Path(__file__)),
                turn_numbering='Retail turn is simulator S[902]+1, as already checked by experiments/neow_outcome_frontiers193/choker_receipt.py:68 and experiments/dome_intent_640/retail.py:60.',
                selection_normalization='Compare native hand and screen_state.selected separately against S hand rows whose selected flag is respectively zero or one.',
                segmented_replay='Only a unique archived continue/leave may be consumed on the retail side alone, with a matching dispatch receipt and all requested map/public inventory fields equal. The strict first difference remains recorded.',
                new_retail_processes=0,trained_steps=0,runs=results)
    with (out/'RESULT.json').open('x',encoding='utf-8') as stream:json.dump(result,stream,ensure_ascii=False,indent=2)
    print(json.dumps({'output':str(out),'runs':[dict(seed=r['seed'],historical_boss_actions=r['historical_boss_actions'],replayed_prefix=len(r['replayed_prefix_actions']),replayed_boss=r['replayed_boss_actions'],stop=r['stop']) for r in results]},ensure_ascii=False))


if __name__=='__main__':main()
