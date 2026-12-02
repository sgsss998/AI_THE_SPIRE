from types import SimpleNamespace
from pathlib import Path
import json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_rewards_and_guardian import originals as existing
from ..registered_chaos_casts import capture
from ..registered_death_lifecycle import horn
from . import candidate
from .real import HERE
def run():
    folder=capture.archive(17);rows=[json.loads(x) for x in (folder/'ACTIONS.jsonl').read_text().splitlines()]
    target=rows[115]['before'];assert rows[115]['index']==116
    outcomes={}
    def registered():
        sig,decoder=existing.previous.prior.registered();return candidate.interface_signature(),decoder
    joint=existing.previous.prior.joint;base=bind(joint.base,registered=registered)
    def compose(parent):
        methods=parent.methods
        def checker(sig):
            previous=methods.make_comparator(sig)
            def read(e,f,s):
                dif=previous(e,f,s)
                if s['raw_hash']!=target['raw_hash'] or outcomes:return dif
                bits=[a for a,k in enumerate(f.supported_actions) if k];assert bits==[0,2,3,21,170]
                b={t.policy_id:t for t in e._raw.bindings};real=e._source._env
                def snap(env):
                    v=env.observe();p=horn.cards(horn.backend(env))
                    return dict(hp=int(v[0]),block=int(v[900]),energy=int(v[901]),hand=p[0],discard=p[1],draw=p[2],rng=horn.moves(horn.backend(env)),selection=horn.family.r3.ordinary.observer().inspect(env)['input'])
                for slot in (0,2,3):
                    t=b[slot];assert t.operation=='fixed' and real.is_valid(t.simulator_id)
                    clone=real.clone();assert clone.step(t.simulator_id)
                    outcomes[str(slot)]=dict(sim_id=t.simulator_id,prior=snap(real),after=snap(clone))
                return dif
            return read
        updated=SimpleNamespace(**dict(vars(methods),make_comparator=checker))
        return existing.previous.compose(SimpleNamespace(**dict(vars(parent),methods=updated)))
    build=bind(joint.previous.build,registered=registered,geometry=candidate.geometry,base=base,compose=compose)
    compare=bind(joint.previous.run,registered=registered,edition=candidate,geometry=candidate.geometry,build=build)
    result=compare(folder,17)
    assert result['checked_original_inputs']==120 and not result['unbound_or_different'] and set(outcomes)=={'0','2','3'}
    capture.campaign.write(HERE/'MODEL_BRANCHES.json',dict(signature=candidate.interface_signature().state_sha256,target=target['raw_hash'],branches=outcomes))
if __name__=='__main__':run()
