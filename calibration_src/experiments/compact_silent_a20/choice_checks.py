"""Apply evidence from original games to the exact public contract used for the headless cohorts."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from experiments.compact_silent_a20.retail import natural, opening_battles
from experiments.hidden_boundary193.verify import verify as hidden_checks
from experiments.opening_outcomes193.verify import check_case
from experiments.reward_resolution193.mask_verify import observed_actions
from experiments.reward_resolution193.paid_native.scope import CASES
from experiments.retail_map_layout193.later import prepared, route_fixture
from silent_env.native_compare import json_hash,load_native_capture
from silent_env.silent_a20 import make_session, PolicyEngine, interface_signature, MANIFEST

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=HERE/'choice_receipts'


def read(path):
    return json.loads(path.read_bytes())


def step(s,f,aid):
    return s.step(aid,action_version=f.action_version,frame_id=f.frame_id)


def match(site,label,f,e):
    obj=site/'fixture_control'/'observations'/label
    snap=read(obj/'bridge_snapshot.json')
    ref=read(obj/'evidence.json')['native']
    witness=load_native_capture(obj/'native_prefix.jsonl',ref['capture_id'],bridge_log=obj/'bridge_prefix.jsonl',scope=ref['source_scope'])
    assert witness.evidence['exact_capture_binding'] and witness.evidence['bracket_verified']
    assert witness.evidence['bridge_raw_sha256']==snap['raw_hash']==json_hash(snap['raw'])
    g=snap['raw']['game_state'];n=witness.payload;v=f.state.vector
    assert tuple(v[:6])==(g['current_hp'],g['max_hp'],g['gold'],g['floor'],g['act'],g['ascension_level'])
    assert (n['player']['hp'],n['player']['max_hp'],n['gold'])==tuple(v[:3])
    deck=[(c['id'],c['upgrades'],c['uuid']) for c in g['deck']]
    assert deck==[(c['id'],c['times_upgraded'],c['uuid']) for c in n['master_deck']]
    assert [(c,u) for c,u,_ in deck]==[(e._source._backend.CARD_IDS[int(v[j])-1],int(v[j+1])) for j in range(706,898,2) if v[j]]
    return snap,n


def card_case(seed):
    site=ROOT/'native_runtime'/f'compact_fixture_paid_card_seed{seed}'
    inputs=[json.loads(x)['action_id'] for x in (site/'fixture_control/actions.jsonl').read_bytes().splitlines()]
    e=PolicyEngine();s=make_session(e);f=s.reset(seed)
    captures=[]
    for i in range(len(inputs)+1):
        snap,n=match(site,f'{i:04d}',f,e)
        captures.append(snap['raw']['capture_alignment']['capture_id'])
        v=f.state.vector;g=snap['raw']['game_state']
        if i in (2,3):
            mask=s.real_action_mask(frame_id=f.frame_id)
            assert mask==f.policy_mask==f.supported_actions
            assert tuple(j for j,b in enumerate(mask) if b)==observed_actions(snap['raw'],n)
        if i==2:
            assert [e._source._backend.CARD_IDS[int(v[j])-1] for j in (323,329,335)]==[c['id'] for c in g['screen_state']['cards']]
        if i==4:
            assert s.route_columns(frame_id=f.frame_id)==tuple(q['x'] for q in g['screen_state']['next_nodes'])
        if i<len(inputs):
            f=step(s,f,inputs[i])
    return dict(seed=seed,inputs=inputs,captures=captures)


def shrine():
    seed=42
    site=ROOT/'native_runtime/compact_fixture_permanent_upgrade_seed42'
    e=PolicyEngine();s=make_session(e);f=s.reset(seed)
    for line in (site/'prefix_actions.jsonl').read_bytes().splitlines():
        f=step(s,f,json.loads(line)['action'])
    deck=None; reports=[]
    for i,label in enumerate(('shrine_open','grid','preview','result','map')):
        snap,n=match(site,label,f,e)
        cards=[(c['uuid'],c['upgrades']) for c in snap['raw']['game_state']['deck']]
        if i==0:deck=cards
        expected=[(uid,int(j==2 and i>=3)+upgrade) for j,(uid,upgrade) in enumerate(deck)]
        assert cards==expected
        if label=='preview':
            assert f.supported_actions[173] and f.supported_actions[172] and set(('cancel','confirm')).issubset(snap['raw']['available_commands'])
        reports.append(dict(page=f.page,sequence=snap['sequence'],engine_steps=f.engine_steps))
        if i<4:
            f=step(s,f,(110,111,172,110)[i])
    return dict(seed=seed,frames=reports)


def shrine_cancel():
    site=ROOT/'native_runtime/compact_fixture_permanent_ready_seed42'
    outcome=read(site/'cancel_outcome.json')
    e=PolicyEngine();s=make_session(e);f=s.reset(42)
    for line in (site/'prefix_actions.jsonl').read_bytes().splitlines():
        f=step(s,f,json.loads(line)['action'])
    states=[];first=None
    for record in outcome['frames']:
        if record['action'] is not None:
            f=step(s,f,record['action'])
        snap,n=match(site,record['label'],f,e)
        assert f.engine_steps==record['engine_steps'] and f.page==record['page'] and snap['raw_hash']==record['original_sha256']
        cards=[(c['uuid'],c['upgrades']) for c in snap['raw']['game_state']['deck']]
        if first is None:first=cards
        assert cards==[(uid,level+int(uid==outcome['second_uuid'] and record['label'] in ('result','map'))) for uid,level in first]
        assert (outcome['first_uuid'],outcome['second_uuid'])==(first[2][0],first[3][0])
        if record['label']=='cancelled':
            assert f.state.vector[28]==0 and not any(f.state.vector[325:706:6])
            assert [i for i,v in enumerate(f.supported_actions) if v]==list(range(110,122))
        states.append(dict(label=record['label'],action=record['action'],capture=n['decision_boundary']['kind'],bridge_sequence=snap['sequence']))
    return states


def ending():
    routes=[]
    with TemporaryDirectory() as tmp:
        m=route_fixture(tmp)
        for y in (-1,0,1,2):
            s,f,_=prepared(m,4,y)
            assert f.state.vector[1769]==1 and s.route_columns(frame_id=f.frame_id)==(3,)
            assert s.real_action_mask(frame_id=f.frame_id)==f.policy_mask==f.supported_actions
            assert [i for i,b in enumerate(f.policy_mask) if b]==[110]
            new=step(s,f,110)
            assert new.state.vector[10:12]==(3,y+1) and new.engine_steps==f.engine_steps+1
            routes.append([int(x) for x in new.state.vector[10:12]])
    return routes


if __name__=='__main__':
    signature=interface_signature()
    signature.assert_matches(read(MANIFEST)); sig=signature.metadata()
    results=dict(interface=sig, natural=natural(), battles=opening_battles(), paid_gold={k:check_case(k) for k in ('damage','maxhp')},
                 paid_cards=[card_case(s) for s in (55,57,*(v[3] for v in CASES.values()))],
                 shrine=shrine(), shrine_cancel=shrine_cancel(), act4_routes=ending(),training_eligible=False)
    hidden=hidden_checks(factory=make_session,engine_factory=PolicyEngine)
    hidden['interface']=sig
    signature.assert_matches(read(MANIFEST))
    for name,value in [('RETAIL',results),('HIDDEN',hidden)]:
        (OUT/(name+'.json')).write_text(json.dumps(value,indent=2)+'\n')
    print(len(results['paid_cards']),results['act4_routes'],results['natural']['inputs'],len(hidden['draw']),len(hidden['potions']))
