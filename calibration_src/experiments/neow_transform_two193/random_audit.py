"""Use the original game's Java Random and the observed ordered card pools as an independent oracle."""
import hashlib,json,re,subprocess
from pathlib import Path
from .fixture import HERE,PROJECT,CASES,local_harness
from .session import CompactPolicySession
from experiments.compact_frontier193 import make_session


def load_pools():
    results=[json.loads((PROJECT/'native_runtime'/CASES[k][0]/'offline_pool_evidence.json').read_bytes()) for k in CASES]
    assert all(results[0][k]==results[1][k] for k in ('common','uncommon','rare','curse','neow_draws'))
    assert [x['card_draws'] for x in results]==[0,1]  # The curse draw has already occurred on its GRID.
    r=results[0];pool=r['common']+r['uncommon']+r['rare']
    assert len(set(pool))==len(pool)>0 and not set(pool)&{'Strike_G','Defend_G','Survivor','Neutralize'}
    assert r['neow_draws']==5 and len(r['curse'])==10
    return r,pool


def java_rng():
    h=local_harness()
    jar=h.BASE/'desktop-1.0.jar';compiled=HERE/'retail_rng_classes'
    source=HERE/'RetailRolls.java';stamp=compiled/'build.json'
    expected=dict(source=h.sha(source),jar=h.sha(jar))
    if not stamp.exists():
        compiled.mkdir(exist_ok=True)
        deps=json.loads((HERE/'wallet_pool_build/BUILD.json').read_bytes())['inputs']
        compiler=next(Path(p) for p in deps if 'ecj-' in p)
        subprocess.run([h.BASE/'jre/bin/java','-jar',compiler,'-1.8','-cp',jar,'-d',compiled,source],check=True)
        out=compiled/'RetailRolls.class'
        h.write(stamp,dict(expected,class_sha256=h.sha(out)))
    saved=json.loads(stamp.read_bytes())
    assert all(saved[k]==v for k,v in expected.items()) and h.sha(compiled/'RetailRolls.class')==saved['class_sha256']
    return [h.BASE/'jre/bin/java','-cp',str(compiled)+':'+str(jar),'RetailRolls']


def check_ordered_pools(native, regular):
    headers = PROJECT / 'vendor/sts_lightspeed/include/constants'
    card_header, pool_header = headers / 'Cards.h', headers / 'CardPools.h'
    enum_text = card_header.read_text().split('enum class CardId : std::uint16_t {', 1)[1].split('};', 1)[0]
    names = [value.partition('=')[0].strip() for value in enum_text.split(',') if value.strip()]
    probe = CompactPolicySession()
    probe.reset(0)
    ids = probe._source._backend.CARD_IDS
    assert len(names) == len(ids) and len(set(names)) == len(names)
    wire_ids = dict(zip(names, ids))
    text = pool_header.read_text()
    table = text.split('constexpr CardId colorCardPool[4][72] {', 1)[1].split('};', 1)[0]
    colors = re.findall(r'\{([^}]+)\}', table)
    assert len(colors) == 4
    curse = text.split('static constexpr CardId curseCardPool[] =', 1)[1].split('};', 1)[0]
    for raw, actual in ((colors[1], regular), (curse, native['curse'])):
        assert [wire_ids[k] for k in re.findall(r'CardId::(\w+)', raw)] == actual
    return dict(ordered_regular_ids=len(regular), ordered_curse_ids=len(native['curse']),
                source_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in (card_header, pool_header)})


def check_seeds():
    points=[]
    r,cards=load_pools();cmd=java_rng()
    for seed in range(64):
        backing=CompactPolicySession();env=make_session(backing=backing)
        f=env.reset(seed)
        def act(a):
            nonlocal f
            f=env.step(a,frame_id=f.frame_id,action_version=f.action_version)
        act(110)
        if f.state.vector[335]!=17:continue
        cost=int(f.state.vector[336])
        assert f.supported_actions[112]==(cost!=5)
        if cost!=5:
            assert f.policy_mask is not None
            act(112)
        r0,r1,rc=map(int,subprocess.check_output([*cmd,str(seed),str(r['neow_draws']),str(r['card_draws']),str(len(cards)),str(len(r['curse']))],text=True).strip().split(','))
        expected=([r['curse'][rc]] if cost==5 else [])+[cards[r0],cards[r1]]
        # Different original permanent faces are BASIC and never belong to the reward pool.
        if cost!=5:
            act(121);act(115);act(110)
            v=f.state.vector
        else:
            from .kernel import rules
            from experiments.action193_grid.session import witness
            e=backing._source._env
            assert rules().open(e,cost)
            for n,pos in enumerate((12,6)):
                slot,=[j for j,row in enumerate(witness().describe(e)['rows']) if row[2]==pos]
                assert rules().pick(e,slot,pos,n)
            v=backing._source._capture().state.vector
        names=[backing._source._backend.CARD_IDS[int(v[k])-1] for k in range(706,898,2) if v[k]]
        assert names[11:]==expected,(seed,cost,names[11:],expected)
        points.append(dict(seed=seed,drawback=cost,model_path=cost!=5,card_rolls=[r0,r1],curse_roll=rc if cost==5 else None,
                           resulting_cards=expected))
    assert len(points)==13
    return dict(seeds=points,ordered_pool_comparison=check_ordered_pools(r,cards),
                retail_pool_sizes={k:len(r[k]) for k in ('common','uncommon','rare','curse')},
                retail_counters={'neow':r['neow_draws'],'card_at_gold_grid':0,'card_at_curse_grid':1,'card_pre_curse_draw':r['card_draws']},training_eligible=False)
