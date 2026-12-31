"""Inspect retail class files without loading or launching Slay the Spire."""
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile

from experiments.reward_relic_scope.native_rules import literals
from experiments.neow_rules_patch.verify import JAR, ARCHIVE

HERE = Path(__file__).resolve().parent
PREFIX = 'com.megacrit.cardcrawl.'
RETAIL = '880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b'
NAMES = ('SnakeRing', 'SmilingMask', 'EmptyCage', 'Whetstone', 'Nunchaku',
         'RegalPillow', 'Akabeko', 'Calipers')
MECHANICS={
    'SnakeRing':{'atBattleStart'}, 'SmilingMask':{'onEnterRoom','canSpawn'},
    'EmptyCage':{'onEquip','update','deleteCards'}, 'Whetstone':{'onEquip'},
    'Nunchaku':{'onUseCard'}, 'RegalPillow':{'canSpawn'},
    'Akabeko':{'atBattleStart'}, 'Calipers':set()}
STAGE_TERMS={
    ('rooms.AbstractRoom','endBattle'):('Meat on the Bone','AbstractPlayer.onVictory'),
    ('characters.AbstractPlayer','onVictory'):('AbstractRelic.onVictory','AbstractBlight.onVictory','AbstractPower.onVictory'),
    ('rooms.AbstractRoom','update'):('addGoldToRewards','dropReward','addPotionToRewards','CombatRewardScreen.openCombat'),
    ('rooms.MonsterRoom','dropReward'):('Vintage','addRelicToRewards'),
    ('rooms.AbstractRoom','addPotionToRewards'):('White Beast Statue','returnRandomPotion'),
    ('screens.CombatRewardScreen','setupItemReward'):('Prayer Wheel','rewards.RewardItem.<init>()'),
    ('screens.CombatRewardScreen','openCombat'):('setupItemReward',),
    ('rewards.RewardItem','applyGoldBonus'):('Golden Idol','bonusGold'),
    ('rewards.RewardItem','<init>'):('AbstractDungeon.getRewardCards',),
    ('dungeons.AbstractDungeon','getRewardCards'):('changeNumberOfCardsInReward','PrismaticShard','onPreviewObtainCard'),
    ('rewards.RewardItem','claimReward'):('gainGold','Sozu','obtainPotion','CardRewardScreen.open'),
    ('characters.AbstractPlayer','gainGold'):('Ectoplasm','AbstractRelic.onGainGold'),
    ('characters.AbstractPlayer','obtainPotion'):('PotionSlot','setAsObtained','NOT ENOUGH POTION SLOTS'),
    ('screens.CardRewardScreen','cardSelectUpdate'):('acquireCard','takeReward','closeCurrentScreen'),
    ('screens.CardRewardScreen','acquireCard'):('FastCardObtainEffect.<init>',),
    ('vfx.FastCardObtainEffect','update'):('onObtainCard','SoulGroup.obtain','onMasterDeckChange'),
    ('cards.Soul','obtain'):('masterDeck','CardGroup.addToTop'),
    ('ui.buttons.SkipCardButton','update'):('closeCurrentScreen',),
    ('screens.CombatRewardScreen','rewardViewUpdate'):('RewardItem.claimReward','java.util.Iterator.remove'),
    ('ui.buttons.ProceedButton','update'):('DungeonMapScreen.open',)}
@lru_cache(maxsize=10)
def dump(names):
    cmd = [str(JAR.parent/'jre/bin/java'), '-cp',
           str(ARCHIVE/'oracle_work/tools/classes')+':'+str(JAR.parent/'ModTheSpire.jar'),
           'DumpNativeBytecode',str(JAR),*[PREFIX+n for n in dict.fromkeys(names)]]
    stdout=subprocess.run(cmd,check=True,capture_output=True,text=True).stdout
    blocks={}
    for entry in stdout.split('CLASS ')[1:]:
        header,*methods=entry.split('\nMETHOD ')
        blocks[header.removeprefix(PREFIX)]={}
        for method in methods:
            desc,_,body=method.partition('\n')
            blocks[header.removeprefix(PREFIX)][desc]=body.splitlines()
    return blocks

def sha(data):
    return sha256(data).hexdigest()

def retail():
    assert sha(JAR.read_bytes())==RETAIL
    ignore={'<init>','<clinit>','getUpdatedDescription','makeCopy','setDescription'}
    reference=defaultdict(list)
    stages={}
    relnames=['relics.'+n for n in NAMES]
    extra=('relics.AbstractRelic','actions.GameActionManager','vfx.campfire.CampfireSleepEffect','ui.campfire.RestOption','shop.StoreRelic','shop.ShopScreen')
    defs=dump(tuple(dict.fromkeys([*relnames,*extra,*(c for c,m in STAGE_TERMS)])))
    hooks=('onVictory','onGainGold','onPreviewObtainCard','onObtainCard','onMasterDeckChange','changeNumberOfCardsInReward')
    base=defs['relics.AbstractRelic']
    for name in hooks:
        code,=[v for k,v in base.items() if k.split('(')[0]==name]
        assert code==(['0: ILOAD_1','1: IRETURN'] if name=='changeNumberOfCardsInReward' else ['0: RETURN'])
    for (cl,method),terms in STAGE_TERMS.items():
        matches={k:v for k,v in defs[cl].items() if k.split('(')[0]==method}
        found={}
        for term in terms:
            evidence=[[k,int(l.split(':')[0])] for k,lines in matches.items() for l in lines if term in l]
            assert evidence,(cl,method,term)
            found[term]=evidence
        stages[cl+'.'+method]=found
    docs={};ids={}
    with ZipFile(JAR) as z:
        for n in NAMES:
            d=defs['relics.'+n]
            registered={key.split('(')[0] for key in d}-ignore
            assert registered==MECHANICS[n] and not registered.intersection(hooks)
            init=next(v for k,v in d.items() if k.startswith('<init>'))
            rid=next(line.split('LDC ',1)[1] for line in init if ': LDC ' in line)
            ids[rid.encode()]=n
            docs[n]=dict(native_id=rid,class_sha256=sha(z.read('com/megacrit/cardcrawl/relics/'+n+'.class')),
                         implemented_behaviors=sorted(registered))
        for path in sorted(z.namelist()):
            if not path.startswith('com/megacrit/cardcrawl/') or not path.endswith('.class'):continue
            for rid in set(ids).intersection(literals(z.read(path))):
                name=ids[rid];cl=path.removeprefix('com/megacrit/cardcrawl/').removesuffix('.class').replace('/','.')
                if cl!='relics.'+name:reference[name].append(cl)
        referenced=dump(tuple(sorted({cl for classes in reference.values() for cl in classes})))
        for n in NAMES:
            sites={}
            for cl in reference[n]:
                seen={k: [int(l.split(':',1)[0]) for l in ls
                          if re.match(r'^\d+: LDC(?:_W)? ',l) and l.endswith(' '+docs[n]['native_id'])]
                      for k,ls in referenced[cl].items()}
                assert any(seen.values()),(n,cl)
                sites[cl]={k:v for k,v in seen.items() if v}
            docs[n]['external_literal_read_sites']=sites
        class_sha={c:sha(z.read((PREFIX+c).replace('.','/')+'.class')) for c in defs}
    return dict(jar_sha256=RETAIL,class_sha256=class_sha,base_unchanged_callbacks=hooks,
                relics=docs,retail_method_and_bytecode_offsets=stages,
                claim_scope='Only held listed relics after acquisition has settled, normal first-act MonsterRoom; no claim to same-seed native equivalence.')

def model_endpoints():
    from experiments.compact_transitions193 import DecisionEngine,make_session
    from silent_env.observation import schema
    ref=HERE.parent/'compact_transitions193/COHORT.json';data=json.loads(ref.read_bytes())
    assert sha(ref.read_bytes())=='c251764e852b7b801b91a6981686e77070be0ad88345c6da05ccb5d378035a2c'
    expected={4:('SMILING_MASK',14,43),7:('EMPTY_CAGE',10,None),35:('WHETSTONE',17,None),
              36:('NUNCHAKU',14,None),38:('REGAL_PILLOW',19,None),40:('REGAL_PILLOW',10,4),
              42:('AKABEKO',15,10),54:('CALIPERS',10,42)}
    enums=schema()['enums']
    def label(cl,val):
        return next(k for k,n in enums[cl].items() if n+1==val)
    def held(v):
        return [(label('RelicId',v[j]),int(v[j+1])-1) for j in range(32,112,2) if v[j]]
    result=[]
    for trial in data['new']['runs']:
        seed=trial['seed']
        if seed not in expected:continue
        eng=DecisionEngine();s=make_session(eng);frame=s.reset(seed)
        for action in trial['actions']:
            before=frame
            frame=s.step(action,frame_id=frame.frame_id,action_version=frame.action_version)
        assert frame.page=='REWARD_UNVERIFIED' and frame.policy_mask is None and not any(frame.supported_actions)
        v=before.state.vector;raw=eng._source._current;after=raw.raw_base
        name,gold,potion=expected[seed]
        assert after[6:10]==(2,0,5,0) and v[6:10]==(9,1,5,0)
        assert tuple(v[16:22])==tuple(after[16:22])==(2,0,0,0,0,0)
        assert held(after)[-1][0]==name and after[22]==v[22] and list(after[706:898])==list(v[706:898])
        assert after[322:324]==(4,gold)
        rows=[list(map(int,after[j:j+6])) for j in range(322,706,6) if after[j]]
        assert [x[0] for x in rows]==[4,1,1,1]+([3] if potion else [])+[6]
        assert potion is None or rows[4][1]==potion
        assert (held(v)[-1][1],held(after)[-1][1])==((9,0) if name=='NUNCHAKU' else (-1,-1))
        result.append(dict(seed=seed,floor=int(after[3]),final_public_action=trial['actions'][-1],floor_gold=int(after[2]),
            enemy=[label('MonsterId',v[j]) for j in range(993,1253,52) if v[j]],actual_relics_before=held(v),actual_relics_after=held(after),
            potion_slots=[None,None],deck_size=int(after[22]),gold_row=gold,potion=potion,
            backend_row_kinds_in_order=[r[0] for r in rows],expected_overview_from_retail_and_layout_controls=['GOLD']+(['POTION'] if potion else [])+['CARD'],
            backend_cards_audit_only=[(label('CardId',row[1]),row[2]) for row in rows if row[0]==1],packet_sha256=raw.packet_sha256))
    assert len(result)==8
    return result

def existing_native():
    from silent_env.native_compare import load_native_capture,json_hash
    root=HERE.parents[1]/'native_runtime'
    refs={'compact_fixture_reward_001':range(6,10),'compact_fixture_reward_002':range(6,13),
          'compact_native_004':range(50,57)}
    result=[]
    for name,wanted in refs.items():
        dest=root/name;points=dest/('pilot/points' if name=='compact_native_004' else 'fixture_control/observations')
        rows=[]
        for f in sorted(points.glob('*/bridge_snapshot.json')):
            snap=json.loads(f.read_bytes())
            if snap['sequence'] not in wanted:continue
            d=f.parent;proof_path=d/('comparison.json' if name=='compact_native_004' else 'evidence.json')
            proof=json.loads(proof_path.read_bytes())['exact_native_capture' if name=='compact_native_004' else 'native']
            cap=load_native_capture(d/'native_prefix.jsonl',proof['capture_id'],bridge_log=d/'bridge_prefix.jsonl',scope=proof['source_scope'])
            b=snap['raw']['game_state'];n=cap.payload
            assert cap.evidence['bridge_sequence']==snap['sequence'] and cap.evidence['bridge_raw_sha256']==snap['raw_hash']==json_hash(snap['raw'])
            assert cap.evidence['exact_capture_binding'] and b['gold']==n['gold'] and b['screen_type']==n['public_ui']['kind']
            assert b['room_type']=='MonsterRoom' and b['class']=='THE_SILENT' and b['ascension_level']==20
            held=[(r['id'],r['counter']) for r in n['relics']]
            assert held==[(r['id'],r['counter']) for r in b['relics']]
            assert [r['uuid'] for r in n['master_deck']]==[r['uuid'] for r in b['deck']]
            assert [r['id'] for r in n['potions']]==[r['id'] for r in b['potions']]
            ui=n['public_ui']['fields'];cm=b['screen_state'];view={}
            if b['screen_type']=='COMBAT_REWARD':
                assert [r['type'] for r in ui['rewards']]==[r['reward_type'] for r in cm['rewards']]
                for x,y in zip(ui['rewards'],cm['rewards']):
                    if x['type']=='GOLD':assert x['gold']==y['gold']
                    if x['type']=='POTION':assert x['potion']['id']==y['potion']['id']
                    if x['type']=='CARD':assert 'cards' not in y and 'cards' not in x and x['cards_visibility'].startswith('not_opened')
                view['overview']=cm['rewards']
            if b['screen_type']=='CARD_REWARD':
                visible=[(x['id'],x['upgrades']) for x in cm['cards']]
                assert visible==[(card['id'],card['times_upgraded']) for card in ui['offered_cards']]
                assert [card['uuid'] for card in cm['cards']]==[card['uuid'] for card in ui['offered_cards']]
                view['revealed']=visible
            rows.append(dict(sequence=snap['sequence'],capture_id=proof['capture_id'],screen=b['screen_type'],
                relics=held,gold=n['gold'],deck_size=len(n['master_deck']),potion_belt=[x['id'] for x in n['potions']],**view))
        assert [r['sequence'] for r in rows]==list(wanted)
        result.append(dict(instance=name,bridge_session=proof['source_scope']['bridge_session'],frames=rows))
    return result

if __name__=='__main__':
    evidence=dict(retail=retail(),current_simulator_only=model_endpoints(),original_recordings=existing_native(),
                  accepted_new_actions=0,new_graphical_starts=0,training_eligible=False)
    (HERE/'RESULT.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n')
