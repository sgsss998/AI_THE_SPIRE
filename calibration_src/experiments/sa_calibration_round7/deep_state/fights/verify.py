from pathlib import Path
from collections import Counter
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round6.reference import sha,write
from experiments.ordinary_reward_hooks193.audit import RETAIL
from experiments.retail_map_layout193.later import evidence
from ... import board_and_campfire as runtime
from ...grids.verify import step
from ...deep.entry import prepared
from ...death_family.thief_rewards.observation.build import build
from silent_env.observation import schema
from .original import original

HERE=Path(__file__).resolve().parent
def cells(s):return s.split(',') if s else []
def parse(text):
    result=[]
    for line in text.splitlines():
        c=line.split('\t')
        if c[0]=='BEGIN':
            result.append(dict(encounter=c[1],seed=int(c[2]),floor=int(c[3]),strategy=c[4],states=[],actions=[]))
        elif c[0]=='FRAME':
            hand,draw,discard,exhaust=map(cells,c[5:9])
            state=dict(turn=int(c[1]),hp=int(c[2]),block=int(c[3]),energy=int(c[4]),hand=hand,
                       draw=sorted(draw),discard=sorted(discard),exhaust=sorted(exhaust),draw_top=draw[-1] if draw else None,
                       intents=cells(c[9]),enemy_hp=list(map(int,cells(c[10]))),enemy_block=list(map(int,cells(c[11]))),
                       legal=sorted(map(int,cells(c[12]))))
            result[-1]['states'].append(state)
        elif c[0]=='ACTION':result[-1]['actions'].append(int(c[1]))
        elif c[0]=='END':result[-1].update(hp_at_death=int(c[1]),retail_queue_actions=int(c[2]))
    return result
INTENT={v+1:k for k,v in schema()['enums']['Intent'].items()}
def state(e,f):
    v=f.state.vector;b=e._source._backend.CARD_IDS
    def names(base,count,stride):
        return [b[int(v[j])-1] for j in range(base,base+count*stride,stride) if v[j]]
    monsters=[i for i in range(993,1253,52) if v[i]]
    return dict(turn=int(v[902])+1,hp=int(v[0]),block=int(v[900]),energy=int(v[901]),hand=names(1253,10,6),
                draw=sorted(names(1313,64,2)),discard=sorted(names(1441,64,2)),exhaust=sorted(names(1569,64,2)),
                draw_top=b[int(v[3118])-1] if v[3120]==2 else None,
                intents=[f"{INTENT[int(v[j+7])]}:{int(v[j+8])}:{int(v[j+9])}" for j in monsters],
                enemy_hp=[int(v[j+1]) for j in monsters],enemy_block=[int(v[j+3]) for j in monsters],
                legal=[i for i,bit in enumerate(f.supported_actions) if bit])
def annotated_case(fix,case):
    seed,floor=case['seed'],case['floor'];e,s,f=prepared(runtime,seed,lambda c:fix.enter(c,floor,case['encounter']=='heart'))
    f=step(s,f,110)
    assert f.state.vector[4]==4 and f.state.vector[3]==floor
    rows=[]
    for i,(original_state,action) in enumerate(zip(case['states'],case['actions'],strict=True)):
        if f.done:break
        actual=state(e,f)
        differences={k:{'original':val,'simulator':actual[k]} for k,val in original_state.items() if actual[k]!=val}
        rows.append(dict(before_action=i,action=action,original=original_state,differences=differences))
        if not f.supported_actions[action]:break
        f=step(s,f,action)
    end=dict(hp=int(f.state.vector[0]),done=bool(f.done),model_legal=[i for i,on in enumerate(f.supported_actions) if on])
    return dict(**{k:v for k,v in case.items() if k not in ('states','actions')},comparisons=rows,terminal=end,
                first_difference=next((r['before_action'] for r in rows if r['differences']),None),
                whole_actions=len(rows)==len(case['states']) and end==dict(hp=0,done=True,model_legal=[]))
def run():
    cases=[(kind,seed,floor,policy) for seed in [35,36,42,71,208,500] for kind in ('elites','heart')
        for floor in ([5,55] if kind=='elites' and seed==35 else [6,56] if seed==35 else [55] if kind=='elites' else [56])
        for policy in (('pass','left','right') if kind=='elites' else ('pass','left'))]
    cases=parse(original(cases))
    with TemporaryDirectory() as tmp:
        module=build(tmp,HERE/'entry.cpp','_r7_fight_entry')
        results=[annotated_case(module,c) for c in cases]
    differences=Counter(k for row in results for trace in row['comparisons'] for k in trace['differences'])
    totals=dict(cases=len(results),endings=sum(r['whole_actions'] for r in results),frames=sum(len(r['comparisons']) for r in results),
                field_groups=sum(len(f['original']) for r in results for f in r['comparisons']),
                differing_field_groups=sum(differences.values()),differences=dict(differences))
    doc=dict(scope='Directed Silent A20 fourth-act combat, ordinary starter deck 66 HP, against original Java rules with an isolated queue driver. Both processes see the same seed and fixture. No game window is launched.',retail_sha256=RETAIL,
             oracle_sha=sha(HERE/'RetailFight.java'),runtime=runtime.__name__,interface=runtime.interface_signature().metadata(),
             original_act4_map_snapshot=evidence(4)[2]['digest'],totals=totals,cases=results)
    assert totals['cases']==totals['endings']==35 and totals['frames']==213 and not differences,totals
    write(HERE/'RESULT.json',doc);print(totals)
if __name__=='__main__':run()
