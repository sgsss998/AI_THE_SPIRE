"""Later-act original-game captures, and real A193 steps after an explicitly relocated simulation start."""
from dataclasses import replace
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from .model import HERE,PINNED_BUILD,PINNED_SHA
from .ending import make_session as ending_session
from .verify import PROJECT,from_rows,from_observation,differences,read,relative
from silent_env.native_compare import load_native_capture,json_hash
from silent_env import silent_a20
from experiments.ordinary_reward_hooks193.audit import JAR,ARCHIVE,dump
from silent_env.observation import schema

HEART=(3,3)


def public_heart_layout(nodes,boss_info):
    raw=from_rows(nodes,native=True,external_leaf=HEART)
    assert raw.rooms=={(3,0):'R',(3,1):'$',(3,2):'E'} and raw.roads=={((3,0),(3,1)),((3,1),(3,2)),((3,2),HEART)}
    assert boss_info['status']=='verified_current_map_icon' and boss_info['publicly_inspectable'] and boss_info['visible_now']
    assert boss_info['id']=='The Heart' and boss_info['texture_asset']=='images/ui/map/boss/heart.png'
    return replace(raw,rooms={**raw.rooms,HEART:'B'})


def evidence(act):
    site=PROJECT/f'native_runtime/compact_fixture_retail_map_act{act}_seed35'
    spot=site/'fixture_control/observations/target_map';s=read(spot/'bridge_snapshot.json')
    ref=read(spot/'evidence.json')['native'];ca=s['raw']['capture_alignment']
    n=load_native_capture(spot/'native_prefix.jsonl',ca['capture_id'],bridge_log=spot/'bridge_prefix.jsonl',scope=ref['source_scope'])
    assert n.evidence['bracket_verified'] and n.evidence['exact_capture_binding'] and n.evidence['bridge_raw_sha256']==s['raw_hash']==json_hash(s['raw'])
    pid=read(site/'process.json');ex=read(site/'process_exit.json');res=read(site/'fixture_reservation.json')
    assert pid['pid']==ex['pid'] and ex['returncode']==143 and pid['launch_id']==res['launch_id']
    assert read(site/'fixture_control/initialization_check.json')['initialization_count']==1 and not read(site/'close_before.json')['bridge_status']['pending']
    budget=read(PROJECT/'reports/NATIVE_FIXTURE_BUDGET.json')
    charge,=[r for r in budget['reservations'] if r['reservation_id']==res['reservation_id']]
    assert charge['actual_initialization_observed'] and charge['initialization_count']==1
    ev=[json.loads(l) for l in (site/'map_fixture_events.jsonl').read_bytes().splitlines()]
    assert ev[0]['native_act']==1 and ev[0]['original_seed']==35
    assert [r['event'] for r in ev]==(['source_observed']+(['three_fixture_keys_set'] if act==4 else [])+
            ['original_transition_requested','original_target_dungeon_initialized','original_map_open'])
    assert ev[-1]['native_act']==act and ev[-1]['dungeon']==('TheEnding' if act==4 else 'TheBeyond') and ev[-1]['screen']=='MAP'
    g=s['raw']['game_state'];p=n.payload
    assert g['seed']==35 and g['act']==act and g['floor']==2 and [p['public_run_keys'][k] for k in ('ruby','sapphire','emerald')]==[act==4]*3
    return g,p,dict(instance=site.name,reservation=res['reservation_id'],exit=ex,bridge_sequence=s['sequence'],digest=s['raw_hash'],capture=ca['capture_id'],
                    native_opening_floor=g['floor'],initialization_count=1,private_archive=relative(spot))


def route_fixture(dst):
    assert sha256(PINNED_BUILD.read_bytes()).hexdigest()==PINNED_SHA
    record=read(PINNED_BUILD)['modules']['_fixture_setup']
    target=Path(dst)/record['file'].replace('_fixture_setup','_retail_map_route')
    args=list(record['args'])
    args[args.index(str(PINNED_BUILD.parent/'sources/_fixture_setup.cpp'))]=str(HERE/'route.cpp')
    args[-1]=str(target);subprocess.run(args,check=True)
    spec=importlib.util.spec_from_file_location('_retail_map_route',target)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod


def prepared(module,act,y,wrap=silent_a20.make_session,*,engine_factory=silent_a20.PolicyEngine):
    engine=engine_factory()
    s=wrap(engine)
    source=engine._source
    original=source._capture
    used=[]
    def target_once():
        if not used:
            module.enter(source._env,act,y)
            used.append(True)
        return original()
    # Only redirect this isolated engine's initial capture. The model and every subsequent step use their usual path.
    source._capture=target_once
    # Use the public fixture reset so that a mid-run map is not mislabeled as a new Neow conversation.
    source.reset_fixture=lambda request:source.reset(35,ascension=20,final_act=True)
    try:f=s.reset_fixture({'op':'retail_map_directed_entry'})
    finally:
        del source._capture
        del source.reset_fixture
    assert used and f.state.vector[4:8]==(act,20,5,0) and f.engine_steps==0
    return s,f,engine


def route_check(module,act,y):
    from experiments.stolen_gold193.session import GoldEngine
    s,f,e=prepared(module,act,y,engine_factory=GoldEngine)
    v=f.state.vector
    row_data=[(ix,list(v[322+6*ix:328+6*ix])) for ix in range(7) if v[322+6*ix]]
    ids=[i for i,x in enumerate(f.supported_actions) if x]
    mask=None if f.policy_mask is None else [i for i,x in enumerate(f.policy_mask) if x]
    public=dict(index_y=y,global_map_choice_count=v[1769],policy_commands=ids,full_mask=mask,rows=row_data)
    if act==3:assert ids==[110,111,112,113]
    else:assert ids==[110]
    # Execute each first-row destination on separate real model sessions; only one map move per branch.
    moved=[]
    for i,aid in enumerate(ids):
        if i:s,f,e=prepared(module,act,y,engine_factory=GoldEngine)
        nxt=s.step(aid,frame_id=f.frame_id,action_version=f.action_version)
        w=nxt.state.vector
        moved.append(dict(action=aid,location=list(w[10:12]),floor=int(w[3]),room=int(w[8]),battle=bool(w[7]),page=nxt.page))
        assert nxt.engine_steps-f.engine_steps==1 and w[10:12]==(row_data[i][0],y+1)
        if act==4 and y==2:
            assert w[7] and w[8]==schema()['enums']['Room']['BOSS']+1
            assert any(q['encounter']=='The Heart' for q in e._source._env.episode()['path'] if q['fought'])
        elif act==4:
            assert w[8]!=schema()['enums']['Room']['BOSS']+1
    if act==4:
        trial, before, backing=prepared(module,act,y,wrap=ending_session)
        assert before.state.vector[:1769]+before.state.vector[1770:]==v[:1769]+v[1770:]
        assert before.policy_mask==f.policy_mask and before.supported_actions==f.supported_actions
        assert before.state.vector[1769]==1 and trial.route_columns(frame_id=before.frame_id)==(3,)
        post=trial.step(110,frame_id=before.frame_id,action_version=before.action_version)
        assert list(post.state.vector[10:12])==moved[0]['location'] and post.engine_steps==before.engine_steps+1
        public['separate_candidate']=dict(count=1,same_masks=True,route_columns=[3],destination=list(post.state.vector[10:12]))
    public['destinations_after_action']=moved
    return public,v


def retail_rules():
    cm=JAR.parent/'mods/CommunicationMod.jar'
    args=[str(JAR.parent/'jre/bin/java'),'-cp',str(ARCHIVE/'oracle_work/tools/classes')+':'+str(JAR.parent/'ModTheSpire.jar'),
          'DumpNativeBytecode',str(cm),'communicationmod.ChoiceScreenUtils']
    raw=subprocess.check_output(args,text=True)
    methods={b.splitlines()[0].split('(')[0]:b.splitlines()[1:] for b in raw.split('\nMETHOD ')[1:]}
    rule=methods['bossNodeAvailable']
    assert all(any(t in l for l in rule) for t in ['BIPUSH 14','LDC_W TheEnding','MapRoomNode.y:I','ICONST_2','IF_ICMPNE ->37'])
    menu=methods['getMapScreenChoices']
    assert any('bossNodeAvailable' in x for x in menu) and any('LDC_W boss' in x for x in menu)
    retail=dump(('dungeons.TheEnding','dungeons.TheBeyond'))
    return dict(communication_boss_available=rule,unique_boss_menu=menu[:13],
                map_generation={c:[l for sig,ls in ms.items() if '<init>(Lcom/megacrit/cardcrawl/characters/AbstractPlayer;Ljava/util/ArrayList;)' in sig for l in ls if 'generate' in l and 'Map' in l]
                                for c,ms in retail.items()})


def verify():
    studies=[]
    with TemporaryDirectory() as tmp:
        module=route_fixture(tmp)
        for act in (3,4):
            g,p,stamp=evidence(act);native=p['public_ui']['fields']['nodes']
            routes,v=route_check(module,act,-1)
            m=from_observation({'nodes':[v[112+2*i:114+2*i] for i in range(105)],'emerald_observed':v[24:26]})
            raw=from_rows(g['map'],external_leaf=HEART if act==4 else None)
            render=from_rows(native,native=True,external_leaf=HEART if act==4 else None)
            assert raw.physical()==render.physical()
            assert [n['x'] for n in g['screen_state']['next_nodes']]==[r[0] for r in routes['rows']]
            assert g['screen_state']['boss_available'] is False
            assert raw.key=={} and len(render.key)==len(render.rooms)
            rawdiff=differences(render,m)
            unified=public_heart_layout(native,p['public_map_boss']) if act==4 else render
            sem= differences(unified,m)
            assert not any(sem.values())
            if act==4:assert rawdiff['rooms']==[{'x':3,'y':3,'native':None,'model':'B'}] and not any(vv for k,vv in rawdiff.items() if k!='rooms')
            else:assert not any(rawdiff.values())
            studies.append(dict(act=act,receipt=stamp,retail_keys=p['public_run_keys'],raw_node_count=len(raw.rooms),model_node_count=len(m.rooms),
                raw_ordinary_graph_edges=len(raw.roads),last_row_boss_edges=len(raw.boss),original_start_choices=g['choice_list'],
                raw_vs_model=rawdiff,semantic_vs_model=sem,entry=routes,model_green=list(v[24:26]),retail_green=[list(k) for k,on in render.key.items() if on],
                native_before_first_map=g['screen_state']['current_node'],model_before_first_map=list(v[10:12]),
                actual_boss_button_at_entry=g['screen_state']['boss_available'],current_boss_icon=p['public_map_boss'],
                conditional_fourth_act_map_positions=[route_check(module,4,y)[0] for y in (0,1,2)] if act==4 else []))
    return dict(kind='targeted_same_seed_retail_map',natural_runs=0,targeted_initializations=2,simulated_whole_runs=0,training_eligible=False,retail_rules=retail_rules(),studies=studies)


if __name__=='__main__':
    result=verify();(HERE/'LATER_ACTS.json').write_text(json.dumps(result,indent=2)+'\n')
    print([(r['act'],r['raw_node_count'],r['model_node_count'],r['raw_vs_model']['rooms']) for r in result['studies']])
