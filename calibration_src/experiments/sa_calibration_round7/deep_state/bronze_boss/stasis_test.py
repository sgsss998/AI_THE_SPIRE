from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round3.fresh.replay import model
from experiments.sa_calibration_round6.reference import read,write
from experiments.ordinary_reward_hooks193.audit import dump, RETAIL
from ..gremlin_leader.verify import at,step
from ...death_family.thief_rewards.observation.build import build
from . import candidate,stasis

HERE=Path(__file__).resolve().parent


def run():
    q=read(HERE/'route80.json');line=q['actions'];k=623
    with TemporaryDirectory() as tmp:
        probe=build(tmp,HERE/'stasis_pair.cpp','_r7_bronze_stasis_pair')
        pairs=[]
        for swapped in (False,True):
            e,s,f=at(candidate,q['seed'],line[:k-1]);source=e._source;original=source._capture
            seen=[]
            def capture():
                if not seen:
                    probe.prepare(source._env,swapped)
                    seen.append(True)
                return original()
            source._capture=capture
            try:f=step(s,f,line[k-1])
            finally:del source._capture
            assert seen
            rows=stasis.captured(e,f)
            before=model(f,e);after=step(s,f,line[k]);next_state=model(after,e)
            assert before['enemies'][2][1]==9 and next_state['enemies'][2][1]==0
            pairs.append((f,rows,next_state))
        (a,ar,aa),(b,br,bb)=pairs
        assert a.state.vector==b.state.vector and a.supported_actions==b.supported_actions and a.policy_mask==b.policy_mask
        assert ar[:8]==br[8:] and ar[8:]==br[:8] and ar[0]!=ar[8]
        assert aa['hand'][:-1]==bb['hand'][:-1] and aa['hand'][-1]!=bb['hand'][-1]
        klass='powers.StasisPower';methods=dump((klass,))[klass];death=methods['onDeath()V']
        assert any('StasisPower.card' in x for x in death) and any('MakeTempCardInHandAction' in x for x in death)
        write(HERE/'STASIS.json',dict(seed=q['seed'],normal_source='route80.json',real_actions_into_source=k,
             pair_setup='Both actual Bronze Orbs already hold different cards. Set the right one to 9 HP in both calibration fixtures. Reverse the two card ownerships in the second fixture.',
             equal_full_old_s=len(a.state.vector),equal_old_mask=True,one_public_action=line[k],
             left_right_a=[ar[:8],ar[8:]],left_right_b=[br[:8],br[8:]],returned_cards=[aa['hand'][-1],bb['hand'][-1]],
             real_remaining_hand=aa['hand'][:-1],real_jar=RETAIL,on_death=death))
        print('Hidden ownership collision:',len(a.state.vector),line[k],aa['hand'][-1],bb['hand'][-1],flush=True)
if __name__=='__main__':run()
