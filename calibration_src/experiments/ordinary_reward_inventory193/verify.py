"""Validate first-act ordinary rewards with same-source retail capture brackets and public model actions."""
from hashlib import sha256
import json
from pathlib import Path

from experiments.ordinary_reward_inventory193.session import InventoryEngine,make_session,EventSession,OpeningVersion
from experiments.public_hand_fees.session import SUFFIX
from silent_env.action193 import choice_action
from silent_env.native_compare import json_hash,verify_capture_record
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NAMES=('SMILING_MASK','EMPTY_CAGE','WHETSTONE','NUNCHAKU','REGAL_PILLOW','REGAL_PILLOW','AKABEKO','CALIPERS')
SEEDS=(4,7,35,36,38,40,42,54)
CHECKPOINT=ROOT/'experiments/compact_transitions193/COHORT.json'
AUDIT=ROOT/'experiments/ordinary_reward_hooks193/RESULT.json'
def sha(p):return sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def lines(p):return [json.loads(l) for l in p.read_bytes().splitlines() if l]
def require(ok,why):
    if not ok:raise ValueError(why)
def sid(f):
    return set(i for i,bit in enumerate(f.supported_actions) if bit)
def step(s,f,a):return s.step(a,frame_id=f.frame_id,action_version=f.action_version)
def options(f):
    v=f.state.vector
    return [tuple(map(int,v[k:k+6])) for k in range(322,706,6) if v[k]]
def deck(v,backend):
    return [(backend.CARD_IDS[int(v[j])-1],int(v[j+1])) for j in range(706,898,2) if v[j]]
def roster():
    assert sha(CHECKPOINT)=='c251764e852b7b801b91a6981686e77070be0ad88345c6da05ccb5d378035a2c'
    return {r['seed']:r for r in read(CHECKPOINT)['new']['runs'] if r['seed'] in SEEDS}
def frozen_endpoint(seed):
    row=roster()[seed];e=InventoryEngine();s=make_session(e);f=s.reset(seed)
    for a in row['actions']:f=step(s,f,a)
    require(f.page=='COMBAT_REWARD' and not f.done and f.policy_mask is None and not f.training_eligible,
            'Unverified reward frame or complete mask claimed')
    return e,s,f

def wrong_frame(s,old,a):
    try:step(s,old,a)
    except StaleFrameError:return
    raise AssertionError('A previously consumed decision was accepted')

def not_on_screen(s,live,a):
    try:step(s,live,a)
    except UnverifiedSemanticsError:return
    raise AssertionError('Unknown/unsupported action was accepted')

def simulate(seed):
    evidence=next(r for r in read(AUDIT)['current_simulator_only'] if r['seed']==seed)
    e,s,f=frozen_endpoint(seed);initial=f.state.vector;backend=e._source._backend
    held=initial[32:112];p=evidence['potion'];cards=evidence['backend_cards_audit_only'];gain=evidence['gold_row']
    start_deck=deck(initial,backend)
    expect=[(4,gain,0,0,0,1)]+([(3,p,0,0,0,1)] if p else [])+[(15,0,0,0,0,1)]
    require(options(f)==expect and initial[1769]==len(expect) and not any(row[0]==1 for row in options(f)),
            'Bad unopened rows, order or hidden bundle exposed')
    require(sid(f)=={171,*[choice_action(i) for i in range(len(expect))]},'Wrong executable overview buttons')
    mark=e._source._current.packet_sha256;not_on_screen(s,f,189)
    require(e._source._current.packet_sha256==mark,'Invalid action advanced backing state')
    # Take a potion while gold is still the first button. The refreshed first gold action
    # must still buy exactly the gold and cannot act as a repeated potion claim.
    if p:
        previo=f;f=step(s,f,111);wrong_frame(s,previo,111)
        require(f.state.vector[17]==p and f.state.vector[2]==initial[2] and options(f)==[expect[0],expect[-1]],'Wrong potion slot or row')
    previo=f;f=step(s,f,110);wrong_frame(s,previo,110)
    require(f.state.vector[2]==initial[2]+gain and options(f)==[expect[-1]],'Wrong gold receipt')
    deck_before=deck(f.state.vector,backend);previo=f;f=step(s,f,110)
    require(f.page=='CARD_REWARD' and f.policy_mask is None,'Card details not opened or complete mask wrongly claimed')
    shown=options(f)
    from silent_env.observation import schema
    ids=schema()['enums']['CardId']
    require(shown==[(1,ids[c]+1,u,0,0,1) for c,u in cards] and sid(f)=={110,111,112,177},'Wrong card targets/upgrades')
    first_detail=f;f=step(s,f,177);wrong_frame(s,first_detail,177)
    require(f.page=='COMBAT_REWARD' and options(f)[0]==expect[-1] and
            all(r[4:]==(1,0) for r in options(f)[1:]) and f.state.vector[1769]==1 and
            sid(f)=={110,171} and deck(f.state.vector,backend)==deck_before,'Skip claimed or erased the reward')
    f=step(s,f,110);require(options(f)==shown,'Reopen changed offered cards')
    old=f;f=step(s,f,111);wrong_frame(s,old,111)
    obtained=(backend.CARD_IDS[shown[1][1]-1],shown[1][2])
    require(deck(f.state.vector,backend)==start_deck+[obtained] and not options(f)
            and f.state.vector[2]==initial[2]+gain and sid(f)=={171},'Selected card or wallet differs')
    not_on_screen(s,f,110);f=step(s,f,171)
    require(f.state.vector[6]==5 and f.state.vector[32:112]==held and deck(f.state.vector,backend)==start_deck+[obtained],
            'Leave did not preserve inventory')
    e2,s2,d=frozen_endpoint(seed);quick=step(s2,d,171)
    require(quick.state.vector[6]==5 and quick.state.vector[:6]==d.state.vector[:6]
            and quick.state.vector[16:24]==d.state.vector[16:24] and quick.state.vector[32:112]==d.state.vector[32:112]
            and quick.state.vector[706:898]==d.state.vector[706:898],'Direct leave gave a reward')
    return dict(seed=seed,rows=expect,hidden_before_open=True,backend_audit_packet=evidence['packet_sha256'],
                potion_wire=p,observed_wallets=[int(initial[2]),int(f.state.vector[2])],card=obtained,skip_reopen=True,
                unchanged_direct_leave=True,old_frame_denied=True,empty_row_denied=True,route_columns=s.route_columns(frame_id=f.frame_id))

def live_inputs(seed):
    site=ROOT/f'native_runtime/compact_fixture_ordinary_reward_seed{seed}';folder=site/'reward_audit'
    exit_e=read(site/'process_exit.json');require(exit_e['returncode']==143 and exit_e['pid']==read(site/'process.json')['pid'],'Unclosed original process')
    rec=lines(folder/'commands.jsonl');closed=read(folder/'close.json');require(closed['sequence']==rec[-1]['after']['sequence'],'Unclosed action ledger')
    physical=[]
    for kind in ('choose','confirm'):
        d=read(folder/f'gui_{kind}_dispatch.json');r=read(folder/f'gui_{kind}_after.json')
        require(d['chosen_uuid']==r['chosen_uuid'] and not r['bridge_policy_request'],'GUI recording mislabeled')
        if kind=='choose':
            target,=[item for item in d['native_legal'] if item.get('object_uuid')==d['chosen_uuid'] and item['type']=='choose']
            aid=choice_action(target['choice_index'])
        else:
            require(any(x['type']=='confirm' for x in d['native_legal']) and
                    any(x.get('object_uuid')==d['chosen_uuid'] and x['type']=='unchoose' for x in d['native_legal']),'Unbound GUI confirm')
            aid=172
        physical.append(dict(before=d['before'],after=r['snapshot'],action_id=aid,mode='GUI',chosen_uuid=d['chosen_uuid']))
    all_steps=sorted([dict(r,mode='CM') for r in rec]+physical,key=lambda r:r['before']['sequence'])
    for i,r in enumerate(all_steps):
        require(r['before']['sequence']+1==r['after']['sequence'] and
                (i==0 or r['before']['raw_hash']==all_steps[i-1]['after']['raw_hash']),'Missing replay transition')
    end=all_steps[-1]['after'];br=site/'bridge/sessions'/end['session']
    actual_log=lines(br/'raw.jsonl');packets={r['sequence']:r for r in actual_log}
    oracle=lines(site/'native_oracle'/end['raw']['capture_alignment']['native_session']/'native_oracle.jsonl')
    bycap={v['data']['capture_id']:v for v in oracle if v['kind']=='native_capture'}
    requests=lines(br/'attempts.jsonl')
    for q in rec:
        ds=[v for v in requests if v.get('request_id')==q['request_id'] and v.get('event')=='dispatch_intent']
        require(len(ds)==1 and q['status']=='observed_transition','Ambiguous command')
    return site,all_steps,packets,bycap

def bound(step_,packets,bycap):
    before,after=step_['before'],step_['after']
    packet=packets[after['sequence']]
    b=packet['raw']['capture_alignment'];a=before['raw']['capture_alignment']
    require(packet['raw_hash']==after['raw_hash']==json_hash(after['raw']) and a['native_session']==b['native_session'],'Changed native source')
    scope=dict(native_session=b['native_session'],bridge_session=packet['session'],bridge_sequence=packet['sequence'],
               native_after_sequence=a['native_record_sequence'],native_through_sequence=b['native_record_sequence'])
    return verify_capture_record(bycap[b['capture_id']],bridge_row=packet,scope=scope)

def compare_native(capture,g,model,e,s,*,before_map_fix=False):
    n=capture.payload;v=model.state.vector;backend=e._source._backend;screen=g['screen_type'];rows=options(model)
    require(g['screen_type']==n['public_ui']['kind'] and g['current_hp']==n['player']['hp']==v[0]
            and g['max_hp']==n['player']['max_hp']==v[1] and g['gold']==n['gold']==v[2] and g['floor']==n['floor']==v[3],
            'Wallet, HP or destination differs')
    native_deck=[(q['id'],q['times_upgraded'],q['uuid']) for q in n['master_deck']]
    require(native_deck==[(c['id'],c['upgrades'],c['uuid']) for c in g['deck']] and
            deck(v,backend)==[(a,b) for a,b,c in native_deck],'Permanent card faces, order or upgrades differ')
    belt=[p['id'] for p in n['potions']]
    require(belt==[p['id'] for p in g['potions']]==['Potion Slot']*2 and v[16:22]==(2,0,0,0,0,0),'Potion slots differ')
    relics=[(r['id'],r['counter']) for r in n['relics']]
    require(relics==[(r['id'],r['counter']) for r in g['relics']],'Relics not matched to native')
    from experiments.common_relic193.rules import relic_id
    relic_enum={'Ring of the Snake':'RING_OF_THE_SNAKE','Whetstone':'WHETSTONE','Nunchaku':'NUNCHAKU'}
    require([(relic_id(relic_enum[tag]),ct+1) for tag,ct in relics]==
            [(int(v[j]),int(v[j+1])) for j in range(32,112,2) if v[j]],'Model relic identity or counter differs')
    ui=n['public_ui']['fields'];cm=g['screen_state'];extra={}
    if screen=='COMBAT_REWARD':
        native_rows=ui['rewards'];expected=[]
        require([q['type'] for q in native_rows]==[q['reward_type'] for q in cm['rewards']],'Native and CM row order differs')
        for x,y in zip(native_rows,cm['rewards'],strict=True):
            if x['type']=='GOLD':
                require(x['gold']==y['gold'],'Gold row differs');expected.append((4,x['gold'],0,0,0,1))
            elif x['type']=='CARD':
                require('cards' not in y and 'cards' not in x,'Overview leaked unexposed native faces')
                expected.append((15,0,0,0,0,1))
            else:raise ValueError('Unreviewed original reward type')
        visible=[row for row in rows if row[-1]]
        require(model.page=='COMBAT_REWARD' and visible==expected and v[1769]==len(expected) and model.policy_mask is None,'Wrong public overview or mask')
        require(sid(model)=={171,*[choice_action(j) for j in range(len(expected))]},'Wrong overview action targets')
        extra['visible_rows']=expected;extra['previously_revealed_memory_rows']=[row for row in rows if not row[-1]]
    elif screen=='CARD_REWARD':
        choices=[(c['id'],c['times_upgraded'],c['uuid']) for c in ui['offered_cards']]
        require(choices==[(c['id'],c['upgrades'],c['uuid']) for c in cm['cards']],'Offered cards or instances differ')
        require(model.page=='CARD_REWARD' and v[1769]==len(choices) and model.policy_mask is None
                and all(r[0]==1 and r[3:]==(0,0,1) for r in rows)
                and [(backend.CARD_IDS[r[1]-1],r[2]) for r in rows]==[(a,b) for a,b,u in choices]
                and sid(model)=={177,*[choice_action(j) for j in range(len(choices))]},'Wrong revealed rows, targets or mask')
        extra['offered']=choices
    elif screen=='MAP':
        loc=cm['current_node'];dest=[(z['x'],z['y'],z['symbol']) for z in cm['next_nodes']]
        edges=next(z['edges'] for z in ui['nodes'] if z['x']==loc['x'] and z['y']==loc['y'])
        coords={(z['dst_x'],z['dst_y']) for z in edges}
        visible={(z['x'],z['y']):z['symbol'] for z in ui['nodes']}
        require(coords=={(x,y) for x,y,sym in dest} and all(visible[(x,y)]==sym for x,y,sym in dest),'CM routes differ from native')
        require(v[6]==5 and tuple(v[10:12])==(loc['x'],loc['y']) and all(sym=='?' for x,y,sym in dest)
                and rows==[(7,x,3,0,0,1) for x,y,sym in dest] and sid(model)==set(range(110,110+len(dest))),'Wrong next rooms/buttons')
        if not before_map_fix:
            require(v[1769]==len(dest) and s.route_columns(frame_id=model.frame_id)==tuple(x for x,y,sym in dest),'Postreward map route count differs')
        extra.update(route_count_matches=v[1769]==len(dest),visible_count=int(v[1769]),next_nodes=dest)
    else:raise ValueError(screen)
    return dict(sequence=capture.evidence['bridge_sequence'],capture_id=capture.evidence['capture_id'],
                cm_hash=capture.evidence['bridge_raw_sha256'],page=screen,hp=int(v[0]),wallet=int(v[2]),deck_size=len(native_deck),
                newest_uuid=native_deck[-1][-1],relics=relics,**extra)

def original(seed,baseline=False):
    site,steps,packets,bycap=live_inputs(seed)
    e=InventoryEngine();s=OpeningVersion(EventSession(e)) if baseline else make_session(e)
    model=s.reset(seed)
    for a in (110,111,110):model=step(s,model,a)
    verdict=[];reward_started=False;guids=None;inspected=None;at_entry=None
    for r in steps:
        model=step(s,model,r['action_id'])
        g=r['after']['raw']['game_state'];u=g['screen_type']
        if u=='COMBAT_REWARD':reward_started=True
        if not reward_started:continue
        cp=bound(r,packets,bycap);n=cp.payload
        summary=compare_native(cp,g,model,e,s,before_map_fix=baseline);summary['from_action']=r['action_id']
        if verdict and u=='COMBAT_REWARD' and verdict[-1]['page']=='CARD_REWARD':
            r0=verdict[-1];chosen=r['action_id'];current=[c['uuid'] for c in n['master_deck']]
            if chosen==177:
                require(current==guids,'Skipping inserted a card')
                require(summary['previously_revealed_memory_rows']==[(1,e._source._backend.CARD_IDS.index(a)+1,b,0,1,0) for a,b,k in inspected],'Remembered card face or order differs')
            else:
                require(chosen==110 and len(current)==len(guids)+1 and current[:-1]==guids and current[-1] not in guids,
                        'Acquisition not settled or wrong permanent occurrence')
                card=n['master_deck'][-1];require((card['id'],card['times_upgraded'],card['uuid'])==inspected[0],'Wrong chosen permanent occurrence')
        if u=='CARD_REWARD':
            inspected=summary['offered'];guids=[c['uuid'] for c in n['master_deck']]
        if not verdict:at_entry=cp.payload['player']['hp'];require(not summary['previously_revealed_memory_rows'],'Hidden card leak before opening')
        verdict.append(summary)
    require(len(verdict)==5 and verdict[-1]['page']=='MAP','Incomplete witness')
    physical=[r['before']['sequence'] for r in steps if r['mode']=='GUI']
    return dict(seed=seed,instance=site.name,original_hp_at_reward=at_entry,
        fixed_replay_hp_at_reward=int(frozen_endpoint(seed)[2].state.vector[0]),fixed_actor_whole_fight_equivalence=False,
        actual_combat_inputs_replayed_until_reward=True,gui_physical_sequences=physical,receipt_scope='observed transitions',
        native_process_closed=True,frames=verdict)

def run():
    before=[original(seed,baseline=True)['frames'][-1] for seed in (35,36)]
    assert all(r['visible_count']==7 and not r['route_count_matches'] and len(r['next_nodes'])==1 for r in before)
    compared=[original(seed) for seed in (35,36)];simulated=[simulate(seed) for seed in SEEDS]
    summary=dict(entry_sha256=sha(HERE/'session.py'),before_map_fix=before,native_reward_pairs=compared,
                 simulated_eight=simulated,same_seed_native_reward_transactions=2,model_and_retail_only=[4,7,38,40,42,54],
                 new_graphical_starts_in_verifier=0,training_eligible=False)
    (HERE/'RESULT.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
    return summary

if __name__=='__main__':
    doc=run();print([(r['seed'],len(r['frames']),r['frames'][-1]['next_nodes']) for r in doc['native_reward_pairs']])
