"""Reproduce the dialog-source, transport-jar and mask comparisons without starting a game."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from experiments.policy_neow_opening.verify import ARCHIVE
from silent_env.native_compare import load_native_capture,json_hash
from .native import exact_mask
from .session import CompactPolicySession,TALK,OFFERS

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LIVE=ARCHIVE/'next_iteration/live_v6'
BASE=ROOT/'native_runtime/compact_native_004/game'
CM='12b99249eccfd5245ddb0b6b7575e1a1dfba0ce0ed6fad5bd5bbd4a303897ef5'


@lru_cache
def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def bytecode(jar,names):
    out=subprocess.run([str(BASE/'jre/bin/java'),'-cp',f"{ARCHIVE/'oracle_work/tools/classes'}:{BASE/'ModTheSpire.jar'}",
        'DumpNativeBytecode',str(jar),*names],check=True,capture_output=True,text=True)
    return out.stdout


def prove_rules():
    cm=BASE/'mods/CommunicationMod.jar'
    require_class=['communicationmod.CommandExecutor','communicationmod.ChoiceScreenUtils']
    raw=bytecode(cm,require_class)
    assert digest(cm)==CM
    for text in ('executeCommand(Ljava/lang/String;)Z','CommandExecutor.isCommandAvailable(Ljava/lang/String;)Z',
            'METHOD getAvailableCommands()', 'METHOD isPotionCommandAvailable()', 'INSTANCEOF com.megacrit.cardcrawl.potions.PotionSlot',
            'METHOD getActiveEventButtons()', 'LargeDialogOptionButton.isDisabled:Z','METHOD makeEventChoice(I)V',
            'ChoiceScreenUtils.getActiveEventButtons()','LargeDialogOptionButton.pressed:Z',
            'METHOD getValidChoiceIndex','METHOD getEventScreenChoices()'):
        assert text in raw
    class_sha={}
    for game in (BASE,LIVE/'game_instance'):
        jar=game/'desktop-1.0.jar'
        assert digest(game/'mods/CommunicationMod.jar')==CM
        original=bytecode(jar,['com.megacrit.cardcrawl.neow.NeowEvent#blessing',
                                'com.megacrit.cardcrawl.events.RoomEventDialog#addDialogOption',
                                'com.megacrit.cardcrawl.events.RoomEventDialog#updateDialogOption'])
        block=original.split('CLASS ',2)[1]
        assert block.count('NeowReward.<init>(I)V')==4 and block.count('RoomEventDialog.addDialogOption(Ljava/lang/String;)V')==3
        assert block.count('RoomEventDialog.updateDialogOption(ILjava/lang/String;)V')==1
        with ZipFile(jar) as z:
            class_sha[digest(jar)]={k:sha256(z.read(k)).hexdigest() for k in
                ('com/megacrit/cardcrawl/neow/NeowEvent.class','com/megacrit/cardcrawl/events/RoomEventDialog.class')}
        class_sha[digest(jar)]['selected_method_dump_sha256']=sha256(original.encode()).hexdigest()
    comp,=(x for x in json.loads((ROOT/'native_fixture_work/BUILD.json').read_bytes())['inputs'] if 'ecj-' in x['path'])
    assert digest(Path(comp['path']))==comp['sha256']
    java=str(BASE/'jre/bin/java')
    with TemporaryDirectory() as tmp:
        subprocess.run([java,'-jar',comp['path'],'-1.8','-d',tmp,str(HERE/'EventButtons.java')],cwd=tmp,check=True)
        cp=':'.join((tmp,*[str(BASE/p) for p in ('desktop-1.0.jar','ModTheSpire.jar','mods/CommunicationMod.jar','mods/BaseMod.jar')]))
        out=subprocess.run([java,'-Djava.awt.headless=true','-Duser.home='+tmp,'-cp',cp,'EventButtons'],cwd=tmp,check=True,capture_output=True,text=True)
        result=out.stdout.splitlines()
        assert 'isConfirmButtonAvailable=false' in result and 'isCancelButtonAvailable=false' in result
    layout=json.loads((ROOT/'contracts/actions.json').read_bytes())['a189']
    assert layout['ranges']==dict(play=[0,69],potion_use_no_target=[70,74],potion_use_targeted=[75,104],
        potion_discard=[105,109],choose=[110,169],unchoose_selected_slot=[179,188])
    assert list(layout['controls'].values())==list(range(170,179)) and layout['reserved']==[174,175]
    high=json.loads((ROOT/'contracts/policy_actions_193.json').read_bytes())['displayed_choices']['segments'][1]
    assert high['slots']==[60,63] and high['action_ids']==[189,192]
    return dict(canonical_groups=layout['ranges']|{'controls':layout['controls'],'high_choices':high},
                cm_sha256=CM,cm_method_dump=sha256(raw.encode()).hexdigest(),game_class_sha256=class_sha,
                event_confirm=False,event_cancel=False)


def checked_points():
    paths=[*sorted((ROOT/'native_runtime').glob('*/bridge/sessions/*/raw.jsonl')),
           *sorted(LIVE.glob('bridge/sessions/*/raw.jsonl'))]
    for path in paths:
        base=path.parents[3]
        game=base/('game_instance' if base==LIVE else 'game')
        for line in path.open():
            record=json.loads(line)
            raw=record['raw'];g=raw.get('game_state') or {}
            if g.get('floor')!=0 or (g.get('screen_state') or {}).get('event_id')!='Neow Event':
                continue
            choices=g.get('choice_list') or []
            if choices not in (['talk'],['对话']) and len(choices)!=4:
                continue
            alignment=raw.get('capture_alignment')
            if alignment is None:
                continue
            ns=alignment['native_session']
            if base!=LIVE:
                target=json.loads((base/'target.json').read_bytes())
                assert target['files']['game/mods/CommunicationMod.jar']['sha256']==CM
                assert digest(base/'target.json')==json.loads((base/'process.json').read_bytes())['target_sha256']
            if base!=LIVE:
                assert ' - CommunicationMod (1.2.1)' in (base/'launch.log').read_text()
            assert digest(game/'mods/CommunicationMod.jar')==CM
            snap=dict(raw=raw,raw_hash=record['raw_hash'],sequence=record['sequence'],session=path.parent.name)
            cap=load_native_capture(base/'native_oracle'/ns/'native_oracle.jsonl',alignment['capture_id'],bridge_log=path,
                scope={'native_after_sequence':0,'native_through_sequence':alignment['native_record_sequence'],
                       'bridge_sequence':record['sequence'],'bridge_session':path.parent.name,'native_session':ns})
            assert snap['raw_hash']==json_hash(raw) and cap.evidence['bridge_raw_sha256']==snap['raw_hash']
            yield base,g,snap,cap
            if len(choices)==4:
                break


def verify():
    rules=prove_rules()
    points=[]
    for base,g,snap,cap in checked_points():
        real=exact_mask(snap,cap)
        wallet_variant=exact_mask(snap,cap,require_standard_wallet=False)
        expected=tuple(110<=i<110+len(g['choice_list']) for i in range(193))
        f=CompactPolicySession();s=f.reset(g['seed'])
        if len(g['choice_list'])==4:
            s=f.step(110,frame_id=s.frame_id,action_version=s.action_version)
        compare=f.real_action_mask(frame_id=s.frame_id)
        if real is not None:
            assert real==expected==compare
        if wallet_variant is not None:
            assert wallet_variant==expected
        points.append(dict(seed=g['seed'],instance=base.name,session=snap['session'],sequence=snap['sequence'],
            wallet=g['gold'],deck=len(g['deck']),phase=TALK if len(g['choice_list'])==1 else OFFERS,
            mode='standard_paired' if real is not None else 'wallet_control' if wallet_variant else 'out_of_scope',
            exact_native_capture=cap.evidence['capture_id'],bridge_raw_sha256=snap['raw_hash'],
            actual_true_actions=[i for i,x in enumerate(real) if x] if real else None,
            executable_mask_complete=bool(s.policy_mask) if real else None))
    cohort=[]
    for seed in range(64):
        env=CompactPolicySession();talk=env.reset(seed)
        offers=env.step(110,frame_id=talk.frame_id,action_version=talk.action_version)
        assert [i for i,b in enumerate(talk.policy_mask) if b]==[110]
        assert [i for i,b in enumerate(env.real_action_mask(frame_id=offers.frame_id)) if b]==[110,111,112,113]
        assert all(s<=g for s,g in zip(offers.supported_actions,env.real_action_mask(frame_id=offers.frame_id)))
        if offers.policy_mask is not None:
            assert offers.policy_mask==offers.supported_actions
        cohort.append(dict(seed=seed,talk_complete=True,offers_real_complete=True,offers_executable_complete=offers.policy_mask is not None,
                          executable_offers=[i for i,b in enumerate(offers.supported_actions) if b]))
    return dict(mask_rule_version='silent-neow-opening-legal-a193-v1',rules=rules,paired=points,
                native_scope=dict(Counter(p['mode'] for p in points)),simulation=cohort,
                executable_talk=sum(p['talk_complete'] for p in cohort),
                executable_offers=sum(p['offers_executable_complete'] for p in cohort),training_eligible=False)


if __name__=='__main__':
    data=verify()
    (HERE/'RESULT.json').write_text(json.dumps(data,indent=2)+'\n')
    print(data['native_scope'],data['executable_talk'],data['executable_offers'])
