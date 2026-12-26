"""Compare independent paired retail screens, the installed bridge, and the frozen-simulator projection."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile
from experiments.ordinary_reward_inventory193.verify import live_inputs,bound,step
from experiments.ordinary_reward_inventory193.session import InventoryEngine
from experiments.neow_talk_mask193.verify import BASE,CM,bytecode
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from silent_env.native_compare import load_native_capture,json_hash
from silent_env.action193 import choice_action
from .session import make_session
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def digest(p):return sha256(p.read_bytes()).hexdigest()
def body(methods,name):return [v for m,v in methods.items() if m.split('(')[0]==name]
def require(ok,reason):
    if not ok:raise ValueError(reason)
@lru_cache
def retail():
    cm=BASE/'mods/CommunicationMod.jar'
    assert digest(cm)==CM and digest(JAR)==RETAIL
    for seed in (35,36):
        game=ROOT/f'native_runtime/compact_fixture_ordinary_reward_seed{seed}/game'
        assert digest(game/'mods/CommunicationMod.jar')==CM and digest(game/'desktop-1.0.jar')==RETAIL
    with ZipFile(JAR) as z:
        classes=tuple(p.split('cardcrawl/')[1][:-6].replace('/','.') for p in z.namelist()
                  if p.startswith('com/megacrit/cardcrawl/potions/') and p.endswith('.class') and '$' not in p)
    all_=dump(classes);special={}
    for name,methods in all_.items():
        if name.endswith('AbstractPotion'):continue
        assert not body(methods,'canDiscard'),name
        use=body(methods,'canUse')
        if use:special[name]=use[0]
    assert set(special)=={'potions.'+n for n in ('SmokeBomb','FairyPotion','BloodPotion','FruitJuice','EntropicBrew')}
    generic=all_['potions.AbstractPotion']
    can_use='\n'.join(body(generic,'canUse')[0]);discard='\n'.join(body(generic,'canDiscard')[0])
    assert 'areMonstersBasicallyDead()Z' in can_use and 'RoomPhase.COMBAT:' in can_use and '65: ICONST_0\n66: IRETURN' in can_use
    assert 'events.shrines.WeMeetAgain' in discard and discard.endswith('23: ICONST_1\n24: IRETURN')
    assert special['potions.FairyPotion']==['0: ICONST_0','1: IRETURN']
    assert any('INVOKESPECIAL com.megacrit.cardcrawl.potions.AbstractPotion.canUse()Z' in line for line in special['potions.SmokeBomb'])
    three=[special['potions.'+n] for n in ('BloodPotion','FruitJuice','EntropicBrew')]
    assert three[0]==three[1]==three[2] and three[0][-2:]==['46: ICONST_1','47: IRETURN']
    assert any('WeMeetAgain' in l for l in three[0]) and any('RoomPhase.COMBAT' in l for l in three[0])
    cm_dump=bytecode(cm,['communicationmod.ChoiceScreenUtils','communicationmod.CommandExecutor'])
    methods={a.splitlines()[0].split('(')[0]:a for a in cm_dump.split('METHOD ')[1:]}
    points={
        'getAvailableCommands':('isChooseCommandAvailable','isPotionCommandAvailable','getConfirmButtonText','getCancelButtonText'),
        'isPotionCommandAvailable':('potions.PotionSlot','ArrayList.iterator'),
        'executePotionCommand':('potions.PotionSlot','AbstractPotion.canUse','AbstractPotion.canDiscard','AbstractPotion.targetRequired','TopPanel.destroyPotion'),
        'getCombatRewardScreenChoices':('CombatRewardScreen.rewards','RewardItem.type'),
        'makeCombatRewardChoice':('ArrayList.get','RewardItem.isDone'),
        'getCardRewardScreenChoices':('CardRewardScreen.rewardGroup','AbstractCard.name','ChoiceScreenUtils.isBowlAvailable'),
        'makeCardRewardChoice':('CardRewardScreen.rewardGroup','Hitbox.clicked'),
        'isCardRewardSkipAvailable':('skipButton','isHidden')}
    for k,terms in points.items():assert all(t in methods[k] for t in terms),k
    return dict(cm_sha256=CM,jar_sha256=RETAIL,potion_classes=len(all_),
                use_overrides=sorted(special),discard_overrides=[],cm_method_sha256={
                    k:sha256(methods[k].encode()).hexdigest() for k in points})

# This source describes the real controls without reading model.supported_actions or its mask.
def native_permissions(raw,n):
    g=raw['game_state'];screen=g['screen_type'];b=n['decision_boundary'];ui=n['public_ui']['fields']
    require(raw.get('in_game') and raw.get('ready_for_command') and not raw.get('error') and
            n['stable_decision'] and b['admissible'] and b['kind']=='NONCOMBAT_WAIT' and
            screen==n['public_ui']['kind'] and screen in ('CARD_REWARD','COMBAT_REWARD')
            and g['room_type']=='MonsterRoom' and n['room_class']=='com.megacrit.cardcrawl.rooms.MonsterRoom' and
            g['room_phase']==n['room_phase']=='COMPLETE' and g.get('is_screen_up') and n['screen_up'] and not g.get('combat_state'),
            'Not a ready normal reward decision')
    diag=b['diagnostics'];require(all(diag[x] is False for x in ('popup_open','peeking','input_pending','auto_closing','screen_blocked')),
                                 'Overlay/change still pending')
    labels=g.get('choice_list') or [];controls=set();wanted={'key','click','wait','state'};ss=g['screen_state']
    if screen=='CARD_REWARD':
        require(ss['bowl_available'] is False and not any(r['id']=='Singing Bowl' for r in n['relics'])
                and ui['skip_available'] and ui['skippable'] and ui['skip_button']=={'active':True,'screen_disabled':False,'visible':True},
                'Different skip or bowl page')
        require([(c['id'],c['times_upgraded'],c['uuid']) for c in ui['offered_cards']]==[(c['id'],c['upgrades'],c['uuid']) for c in ss['cards']]
                and labels==[c['name'].lower() for c in ss['cards']],'Independent reward faces mismatch')
        controls.add(177);wanted.add('skip')
    else:
        rewards=ui['rewards'];ordered=[r['type'] for r in rewards]
        require(ordered==[k for k in ('GOLD','POTION','CARD') if k in ordered] and ordered==[r['reward_type'] for r in ss['rewards']]
                and labels==[k.lower() for k in ordered] and all(r['native_index']==i and not r['ignore_reward'] and not r['is_done']
                for i,r in enumerate(rewards)),'Reward rows not active or unrecognized')
        require(not ('POTION' in ordered and all(p['id']!='Potion Slot' for p in n['potions'])),'Full-belt no-claim outside scope')
        controls.add(171);wanted.add('proceed')
    if labels:
        wanted.add('choose');controls.update(choice_action(i) for i in range(len(labels)))
    require(len(g['potions'])==len(n['potions'])==2,'Different belt size')
    for slot,(p,orig) in enumerate(zip(g['potions'],n['potions'],strict=True)):
        require(p['id']==orig['id'],'Different potion identity')
        filled=orig['id']!='Potion Slot'
        use=orig['id'] in {'BloodPotion','Fruit Juice','EntropicBrew'}
        require((p['can_use'],p['can_discard'])==(use,filled),'CM and retail item-specific eligibility disagree')
        if filled:
            require(orig['slot']==slot,'Physical potion slot disagrees');controls.add(105+slot);wanted.add('potion')
        if use:
            require(not orig['target_required'],'Unreviewed targeted potion');controls.add(70+slot)
    require(wanted==set(raw['available_commands']),'CM command set and native rule disagree')
    return controls

def real_runs():
    out=[]
    for seed in (35,36):
        site,steps,packets,natives=live_inputs(seed)
        e=InventoryEngine();s=make_session(e);f=s.reset(seed)
        for a in (110,111,110):f=step(s,f,a)
        for r in steps:
            f=step(s,f,r['action_id'])
            if f.page not in ('CARD_REWARD','COMBAT_REWARD'):continue
            c=bound(r,packets,natives);raw=r['after']['raw']
            expected=native_permissions(raw,c.payload)
            proof=s.reward_legality(frame_id=f.frame_id)
            require(proof is not None and {i for i,v in enumerate(proof.game_mask) if v}==expected
                    and f.policy_mask==f.supported_actions==proof.game_mask,'Model, native and execution masks differ')
            out.append(dict(seed=seed,seq=c.evidence['bridge_sequence'],capture_id=c.evidence['capture_id'],
                     raw_sha256=c.evidence['bridge_raw_sha256'],page=f.page,commands=raw['available_commands'],ids=sorted(expected)))
    return out

def natural():
    base=ROOT/'native_runtime/compact_native_004/pilot';rows=[]
    mapping={}
    for path in (base/'points').glob('*/bridge_snapshot.json'):
        obj=json.loads(path.read_bytes());mapping[obj['sequence']]=(obj,path.parent)
    from experiments.natural_policy_replay.replay import Point,target
    model=make_session();frame=model.reset(1);frames={}
    history=[json.loads(l) for l in (base/'commands.jsonl').read_bytes().splitlines()]
    for entry in history[1:]:
        after=entry['snapshot']['sequence']
        if after>54:break
        receipt=json.loads((base/f'attempt_{entry["index"]:04}.json').read_bytes())
        before=receipt['before'];assert receipt['after']==entry['snapshot'] and receipt['command']==entry['command']
        snap,p=mapping[before['sequence']]
        assert snap==before
        pt=Point(p.name,int(p.name[:4]),snap,json.loads((p/'native_payload.json').read_bytes()),
                 snap['raw']['capture_alignment']['capture_id'])
        aid=target(pt,entry['command'])['a189']
        frame=step(model,frame,aid)
        if after>=50:frames[after]=model.reward_legality(frame_id=frame.frame_id)
    frames[55]=frames[54]  # Passive settle, not a second action. These six checks compare only the mask.
    for seq in range(50,56):
        snap,p=mapping[seq];proof=json.loads((p/'comparison.json').read_bytes())['exact_native_capture']
        c=load_native_capture(p/'native_prefix.jsonl',proof['capture_id'],bridge_log=p/'bridge_prefix.jsonl',scope=proof['source_scope'])
        require(c.evidence['bridge_raw_sha256']==snap['raw_hash']==json_hash(snap['raw']),'Stale snapshot')
        true=native_permissions(snap['raw'],c.payload)
        model_proof=frames[seq]
        require(model_proof is not None and {i for i,v in enumerate(model_proof.game_mask) if v}==true,'Same-seed simulation disagrees on true reward mask')
        if seq>=52:
            require(not model_proof.complete_execution and not model_proof.executable_mask[105],'Unproved discard transition advertised')
        rows.append(dict(seq=seq,capture_id=proof['capture_id'],page=c.payload['screen'],ids=sorted(true),
                         executable=[i for i,v in enumerate(model_proof.executable_mask) if v],
                         actual_potions=[q['id'] for q in c.payload['potions']],commands=snap['raw']['available_commands']))
    require(all(105 in row['ids'] and 70 not in row['ids'] for row in rows if row['seq']>=52),'Missing real discard')
    return rows

def recovered_gold():
    from experiments.reward_sources193.verify import native_sources
    from experiments.reward_ui_adapter.verify import native
    receipt=native_sources()
    where=ROOT/'native_runtime/compact_fixture_shop_001/fixture_control/observations/0010'
    payload,raw=native(where)
    rows=payload['public_ui']['fields']['rewards']
    require([r['native_index'] for r in rows]==[0,1,2,3] and not any(r['is_done'] or r['ignore_reward'] for r in rows)
            and raw['game_state']['choice_list']==['stolen_gold','gold','potion','card'] and 'choose' in raw['available_commands'],
            'Two distinct original gold rows must remain clickable')
    cohort=ROOT/'experiments/ordinary_reward_inventory193/COHORT.json'
    run=next(r for r in json.loads(cohort.read_bytes())['runs'] if r['seed']==15)
    session=make_session();frame=session.reset(15)
    for action in run['actions']:
        x=frame.state.vector
        if frame.page=='COMBAT_REWARD' and x[322:325]==(4,60,1):
            proof=session.reward_legality(frame_id=frame.frame_id)
            actual=[a for a,b in enumerate(proof.game_mask) if b];executable=[a for a,b in enumerate(frame.supported_actions) if b]
            require(actual==[110,111,112,171] and executable==[110,171] and frame.policy_mask is None,'Stolen gold real/executable gate differs')
            return dict(seed=15,simulated_opened_gold_amounts=[60,16],real_actions=actual,executable=executable,
                        native_receipts=receipt,source_layout_includes_extra_potion=True)
        frame=step(session,frame,action)
    raise AssertionError('Double gold not reached')

if __name__=='__main__':
    data=dict(retail=retail(),paired=real_runs(),natural_empty_then_occupied=natural(),recovered_gold=recovered_gold())
    (HERE/'RESULT.json').write_text(json.dumps(data,indent=2)+'\n')
    print(len(data['paired']),len(data['natural_empty_then_occupied']))
