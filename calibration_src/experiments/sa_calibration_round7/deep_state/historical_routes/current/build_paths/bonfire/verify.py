"""Compare each isolated simulator payment to the original Java event on the same full starting deck."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from . import candidate
from ...first import HERE,read,write
from ...automaton.verify import at,step
from experiments.sa_calibration_round7.death_family.thief_rewards.observation.build import build
P=Path(__file__).resolve().parent

def run():
    expected=read(P/'RETAIL.json')
    source=read(HERE/'build_paths/panache-event.json')
    with TemporaryDirectory() as tmp:
        native=build(tmp,P/'payments.cpp','_r7_third_act_bonfire_payments')
        e,s,f=at(candidate,source['seed'],source['actions'])
        assert f.page=='PERMANENT_CARD_SHRINE_INTRO' and e._source._env.steps==f.engine_steps
        actual=native.branch(e._source._env)
        assert len(actual)==len(expected['cases'])==35
        for model,game in zip(actual,expected['cases'],strict=True):
            assert tuple(model[k] for k in ('position','hp','maximum','spirit_poop'))==tuple(game[k] for k in ('position','hp','maximum','spirit_poop'))
            assert e._source._backend.CARD_IDS[model['card_id']-1]==game['card'] and model['gold']==61 and model['same_potions']
        f=step(s,step(s,f,110),110)
        p=e._r7_picker
        injury=next(j for j,pos in enumerate(p.positions) if e._source._backend.CARD_IDS[p.cards[pos][0]-1]=='Injury')
        f=step(s,f,110+injury);assert f.state.vector[28]==1
        f=step(s,f,105);assert f.page=='PERMANENT_CARD_PREVIEW' and f.state.vector[17]==0 and f.state.vector[28]==1
        f=step(s,f,172);settled=f.state.vector
        assert settled[:3]==(70,81,61) and settled[22]==35 and settled[23]==11
        f=step(s,f,110);assert f.state.vector[6]==5 and not any(f.state.vector[17:22])
        write(P/'VERIFIED.json',dict(source_sha256=sha256((P/'session.py').read_bytes()).hexdigest(),
              original_sha256=expected['retail_sha256'],original_methods=expected['methods'],compared=len(actual),
              all_original_choices=expected['cases'],all_simulator_choices=actual,public_curse_and_belt=dict(action=110+injury,resources=settled[:3],relic_count=settled[23],deck_count=settled[22]),
              original_scope=expected['scope']))
if __name__=='__main__':run()
