"""Compare the first native hand with the frozen public A193 session by card occurrence and rendered cost."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

from experiments.compact_transitions193 import DecisionEngine, make_session
from experiments.ordinary_reward_hooks193.audit import dump, JAR, RETAIL
from experiments.public_hand_fees.comparison import hand_terms
from experiments.public_hand_fees.session import HAND, ROW, ATTR, SUFFIX
from silent_env.native_compare import load_native_capture, json_hash

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
COHORT=PROJECT/'experiments/compact_transitions193/COHORT.json'

def read(p):
    return json.loads(p.read_bytes())

def require(ok,why):
    if not ok:raise ValueError(why)

def native_opening(seed):
    site=PROJECT/f'native_runtime/compact_fixture_ordinary_reward_seed{seed}'
    packets=site/'reward_audit/commands.jsonl'
    if not packets.exists():return None
    records=[json.loads(l) for l in packets.read_bytes().splitlines()]
    if not records:return None
    event=records[0]
    a,b=event['before'],event['after']
    require(event['action_id']==111 and event['command']=='choose 1' and event['status']=='observed_transition','Map origin mismatch')
    require(a['sequence']+1==b['sequence'] and a['session']==b['session'],'Nonadjacent entry sequence')
    ar=a['raw']['capture_alignment'];br=b['raw']['capture_alignment']
    require(ar['native_session']==br['native_session'] and ar['capture_sequence']+1==br['capture_sequence'],'Different native sessions/inputs')
    require(a['raw']['game_state']['screen_type']=='MAP' and b['raw']['game_state']['room_type']=='MonsterRoom','Unequal room')
    oracle=site/'native_oracle'/br['native_session']/'native_oracle.jsonl'
    journal=site/'bridge/sessions'/b['session']/'raw.jsonl'
    receipt=(site/'bridge/sessions'/b['session']/'attempts.jsonl').read_bytes().splitlines()
    dispatches=[q for l in receipt if (q:=json.loads(l)).get('request_id')==event['request_id'] and q.get('event')=='dispatch_intent']
    require(len(dispatches)==1,'Missing or duplicate route dispatch')
    scope=dict(native_session=br['native_session'],bridge_session=b['session'],bridge_sequence=b['sequence'],
               native_after_sequence=ar['native_record_sequence'],native_through_sequence=br['native_record_sequence'])
    cap=load_native_capture(oracle,br['capture_id'],bridge_log=journal,scope=scope)
    require(cap.evidence['exact_capture_binding'] and cap.evidence['bridge_raw_sha256']==b['raw_hash']==json_hash(b['raw']),'Hash mismatch')
    n=cap.payload;g=b['raw']['game_state']
    require(n['stable_decision'] and n['decision_boundary']['kind']=='COMBAT_WAIT' and n['decision_boundary']['admissible'],'Unsettled first decision')
    require(g['seed']==seed and g['ascension_level']==20 and g['class']=='THE_SILENT' and g['combat_state']['turn']==1,'Wrong run')
    before_deck=a['raw']['game_state']['deck']
    for old,new in zip(before_deck,g['deck'],strict=True):
        require({k:v for k,v in old.items() if k!='is_playable'}=={k:v for k,v in new.items() if k!='is_playable'},
                'Permanent card data or order changed while entering combat')
    deck=[(c['id'],c['upgrades'],c['uuid']) for c in g['deck']]
    require(deck==[(c['id'],c['times_upgraded'],c['uuid']) for c in n['master_deck']],'Native vs CM permanent instance mismatch')
    require(len(set(c['uuid'] for c in n['hand']))==len(n['hand']),'Native hand occurrences repeated')
    return SimpleNamespace(game=g,payload=n,capture_id=cap.evidence['capture_id']),dict(
        route_session=b['session'],source_scope=scope,capture_id=br['capture_id'],before_raw_sha256=a['raw_hash'],raw_sha256=b['raw_hash'],
        request_id=event['request_id'],public_action=111,receipt_scope='observed transition; temporal, no protocol ack')

def compare(point,frame,backend):
    n,g=point.payload,point.game;v=frame.state.vector
    require(frame.state.state_version.endswith(SUFFIX),'Wrong model fee ABI')
    require(len(n['hand'])==len(g['combat_state']['hand'])==int(v[903])==7,'Not the seven-card opening')
    enemies=g['combat_state']['monsters']
    require(len(enemies)==1 and n['monsters'][0]['id']==enemies[0]['id']=='Cultist' and enemies[0]['current_hp']>0,'Unknown target layout')
    require(not any(x['id']=='Blue Candle' for x in n['relics']),'Curse playability rule is out of scope')
    rows=[]
    for slot,(native,cm) in enumerate(zip(n['hand'],g['combat_state']['hand'],strict=True)):
        k=HAND+ROW*slot
        require((native['id'],native['times_upgraded'],native['uuid'])==(cm['id'],cm['upgrades'],cm['uuid']),
                'Native vs CM hand occurrence mismatch')
        require((native['id'],native['times_upgraded'])==(backend.CARD_IDS[int(v[k])-1],int(v[k+1])),
                f'Card identity/upgrade/order mismatch at slot {slot}')
        expected,model=hand_terms(point,frame,slot)
        require(expected==model,f'Visible fee, playable or target mismatch at slot {slot}')
        require(frame.policy_mask is not None,'Need a total model mask for the card/target checks')
        expected_a=(slot+10 if cm['has_target'] else slot) if cm['is_playable'] else None
        used=[a for a in range(slot,70,10) if frame.supported_actions[a]]
        legal=[a for a in range(slot,70,10) if frame.policy_mask[a]]
        require(used==legal==([] if expected_a is None else [expected_a]),f'Action binding mismatch at slot {slot}')
        rows.append(dict(position=slot+1,id=cm['id'],upgrades=cm['upgrades'],native_uuid=cm['uuid'],
                    raw_internal_cost=cm['cost'],native_visible=expected[0],base_storage=int(v[k+2]),
                    supplemental_flags=int(v[ATTR+1+4*slot+3]),cm_playable=cm['is_playable'],requires_target=cm['has_target'],policy_play_actions=legal))
    return rows

def changed(frame,edits):
    v=list(frame.state.vector)
    for index,val in edits:v[index]=val
    return replace(frame,state=replace(frame.state,vector=tuple(v)))

def one(seed):
    native=native_opening(seed)
    if native is None:return dict(seed=seed,status='awaiting_native_record')
    point,proof=native
    run,=[r for r in read(COHORT)['new']['runs'] if r['seed']==seed]
    require(run['actions'][:4]==[110,111,110,111],'Unexpected diagnostic prefix')
    e=DecisionEngine();s=make_session(e);f=s.reset(seed)
    for a in run['actions'][:4]:
        f=s.step(a,frame_id=f.frame_id,action_version=f.action_version)
    v=f.state.vector;backend=e._source._backend
    deck=[(backend.CARD_IDS[int(v[j])-1],int(v[j+1])) for j in range(706,898,2) if v[j]]
    require(deck==[(c['id'],c['upgrades']) for c in point.game['deck']],'Different permanent lists/order/upgrade')
    rows=compare(point,f,backend)
    curse=next(i for i,r in enumerate(rows) if r['id']=='AscendersBane')
    free=next(i for i,r in enumerate(rows) if r['id']=='Neutralize')
    require(rows[curse]['native_visible'] is None and rows[curse]['raw_internal_cost']==-2 and not rows[curse]['cm_playable'],
            'Bad no-icon control')
    require(rows[free]['native_visible']==0 and rows[free]['raw_internal_cost']==0 and rows[free]['cm_playable'],'Bad zero-cost control')
    tests={'swap_positions':changed(f,[(HAND+curse*ROW,v[HAND+free*ROW]),(HAND+free*ROW,v[HAND+curse*ROW])]),
           'flip_upgrade':changed(f,[(HAND+1,int(not v[HAND+1]))]),
           'treat_hidden_as_zero_icon':changed(f,[(ATTR+1+4*curse+3,2)]),
           'discard_zero_icon_presence':changed(f,[(ATTR+1+4*free+3,0)])}
    mask=list(f.supported_actions);mask[curse]=True;tests['allow_curse_play']=replace(f,supported_actions=tuple(mask))
    caught=[]
    for name,bad in tests.items():
        try:compare(point,bad,backend)
        except ValueError:caught.append(name)
        else:raise AssertionError(name)
    return dict(seed=seed,status='observed',prefix=run['actions'][:4],proof=proof,deck=deck,rows=rows,
                legal_oracle_status=point.payload['independent_legal_actions']['status'],model_state_version=f.state.state_version,
                false_positives_if_direct_raw_comparison=[r['position'] for r in rows if r['raw_internal_cost']!=r['base_storage']],
                negative_controls=caught)

def code():
    assert sha256(JAR.read_bytes()).hexdigest()==RETAIL
    classes=('cards.CardGroup','characters.AbstractPlayer','cards.AbstractCard')
    definitions=dump(classes)
    tests={'cards.CardGroup':{'initializeDeck':['.shuffle(','.isInnate:', '.inBottleFlame:','.inBottleLightning:','.inBottleTornado:'],
                              'shuffle':['Random.randomLong(', 'java.util.Collections.shuffle('],'addToHand':['java.util.ArrayList.add(']},
           'characters.AbstractPlayer':{'draw':['CardGroup.getTopCard(', 'CardGroup.addToHand(', 'CardGroup.removeTopCard(']},
           'cards.AbstractCard':{'renderEnergy':['4: BIPUSH -2','6: IF_ICMPLE ->30','30: RETURN','.getCost('],
                                'canUse':['CardType.CURSE:','Blue Candle','hasEnoughEnergy(']}}
    retail={}
    with ZipFile(JAR) as z:
        for c,methods in tests.items():
            h=sha256(z.read('com/megacrit/cardcrawl/'+c.replace('.','/')+'.class')).hexdigest()
            rows={}
            for name,terms in methods.items():
                ms={k:ls for k,ls in definitions[c].items() if k.split('(')[0]==name}
                rows[name]={word:[(k,int(s.split(':',1)[0])) for k,ls in ms.items() for s in ls if word in s] for word in terms}
                assert all(rows[name].values())
            retail[c]=dict(sha256=h,method_offsets=rows)
    source=PROJECT/'vendor/sts_lightspeed/src/combat/CardManager.cpp';txt=source.read_text()
    terms=['java::Collections::shuffle(idxs.begin(), idxs.end(), java::Random(bc.shuffleRng.randomLong()))',
           'gc.deck.bottleIdxs','deckCard.isInnate()','c = CardInstance(card);','auto c = drawPile.back();',
           'drawPile.pop_back();','auto c = popFromDrawPile();','moveToHand(c);','hand[cardsInHand++] = c;']
    locations={k:next(i for i,l in enumerate(txt.splitlines(),1) if k in l) for k in terms}
    return dict(retail_jar_sha256=RETAIL,retail=retail,reviewed_cpp='vendor/sts_lightspeed/src/combat/CardManager.cpp',
                cpp_sha256=sha256(source.read_bytes()).hexdigest(),cpp_source_lines=locations)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('seeds',nargs='*',type=int,default=[35,36]);args=ap.parse_args()
    result=dict(source=code(),cases=[one(seed) for seed in args.seeds],new_native_starts=0)
    (HERE/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
    print([(c['seed'],c['status']) for c in result['cases']])
