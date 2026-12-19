from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from copy import deepcopy
from pathlib import Path
from random import Random
import json
from experiments.sa_calibration_round6.reference import write,sha
from ..double_split import evidence as sources,verify_contract
from .. import targeted_hand_and_cage as legacy,seven_positions
from ..wall.verify import legal
from ..grids.verify import step
from ..acceptance import gate_test
from . import campaign,regression,episode,geometry,gate,receipts,native_retail,native_menu,runtime,smoke_parent
HERE=Path(__file__).resolve().parent

def check(task):
    module,row=task;ed={x.__name__:x for x in (legacy,runtime,seven_positions,smoke_parent)}[module]
    sig=geometry.signature(ed)
    with geometry.using(sig):
        e,s,f=sources.to(ed,row['seed'],row['actions']);a=204 if row['seed']==sources.SEEDS[1] else 34
        if sig.actions==193:
            assert not legal(f);return dict(seed=row['seed'],width=193,stop=f.action_gaps)
        base=episode.option_row(f.state.vector,a)
        assert base==() and episode.option_row(f.state.vector,192)==tuple(map(int,f.state.vector[700:706]))
        picks=[episode.select(f,legal(f),Random(7),kind,Counter()) for kind in ('fixed','survival','explore')]
        assert all(x in legal(f) for x in picks)
        current=geometry.current()
        assert a in legal(f) and (sig.actions!=224 or episode.option_row(f.state.vector,223)==())
        scoped=native_retail.native_frame(f)
        assert not ed.checks.audit_frame(f),(ed.__name__,ed.checks.audit_frame(f))
        after=step(s,f,a);assert not ed.checks.audit_transition(f,a,after)
        assert episode.endpoint(regression.replace(after,state=regression.replace(after.state,vector=after.state.vector[:3118])),e._source._env,cap_reached=False) is None
        out=dict(seed=row['seed'],width=sig.actions,state=sig.observation_dimension,choice=a,styles=picks)
        if a>=193:
            receipt=receipts.note(f,a,after,0);natural=gate_test.episode(row['seed'],'fixed')
            natural['actions']=[a];natural['scene_counts']={'act1/INVALID/EVENT_SCREEN/NEOW_':2}
            natural['extended_actions']=[receipt];natural['model_interface']=dict(version=sig.action_version,actions=sig.actions,observation=sig.observation_dimension)
            assert gate.verify_episode(natural,dict(seed=row['seed'],strategy='fixed'),current)=={'act1'}
            for corrupt in (dict(extended_actions=[]),dict(actions=[sig.actions]),dict(extended_actions=[dict(receipt,target=5)])):
                try:gate.verify_episode(dict(natural,**corrupt),dict(seed=row['seed'],strategy='fixed'),current)
                except ValueError:pass
                else:raise AssertionError('Gate accepted a false physical receipt')
            game=verify_contract.fixture(e,scoped);oldraw=next(json.loads(l)['before']['raw'] for l in (HERE.parent/'background_native/development/random01/recording/ACTIONS.jsonl').open() if 'play' in json.loads(l)['before']['raw']['available_commands'])
            raw=deepcopy(oldraw);g=raw['game_state'];g['combat_state']['monsters']=game['combat_state']['monsters']
            for m in g['combat_state']['monsters']:
                m.update(is_gone=m.get('is_gone',False),half_dead=False,current_hp=int(m['current_hp']),max_hp=int(m['max_hp']))
            c=g['combat_state']['hand'][0];c.update(is_playable=True,has_target=True)
            ids=native_retail.inventory(raw)
            assert ids[203]=='play 1 6' and ids[40]=='play 1 3' and 193 not in ids
            out.update(extended=receipt,native_sample={k:ids[k] for k in (40,203)},gate_negative_checks=3)
        return out
if __name__=='__main__':
    jobs=[(m.__name__,r) for r in sources.read() for m in (legacy,runtime,seven_positions,smoke_parent)]
    with ProcessPoolExecutor(2) as pool:out=list(pool.map(check,jobs))
    write(HERE/'WIDTHS.json',out)
    print([(r['seed'],r['width'],r.get('choice')) for r in out])
