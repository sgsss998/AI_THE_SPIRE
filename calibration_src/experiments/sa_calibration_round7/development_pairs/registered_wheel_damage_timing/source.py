"""Capture the uncorrected wheel's actual phase, random state and user-visible HP at every native input."""
import gzip,json
from pathlib import Path
from ..registered_courier_and_combat_rewards import edition
from ..registered_wheel_removal import session as old
from ..registered_louse_dagger_turn import native
from ..following_combat.capture import step,legal
from .original import HERE,files

SOURCE=HERE.parent/'registered_courier_and_combat_rewards'/'originals'/'23.json.gz'
def prepare(module=edition):
    r=json.loads(gzip.decompress(SOURCE.read_bytes()))
    e=module.make_engine();s=module.make_session(e);f=s.reset(r['seed'])
    for action in r['rows'][:45]:
        assert action['public_action'] is not None
        f=step(s,f,action['public_action'])
    return e,s,f

def snap(e,f):
    env=e._source._env;raw=e._raw
    return dict(hp=list(f.state.vector[:6]),phase=list(old.probe().phase(env)),page=f.page,options=legal(f),
                state=list(f.state.vector[2968:2984]),raw_head=list(raw.raw_base[5:12]),
                public_head=list(f.state.vector[5:12]),belt=list(f.state.vector[16:22]),
                words=old.wheel.words(old.wheel.observer().audit(env)['all_rng'][6]),id=raw.packet_sha256,
                engine_steps=f.engine_steps,bindings=[(b.policy_id,b.simulator_id,b.operation) for b in raw.bindings])
def run():
    e,s,f=prepare();states=[snap(e,f)]
    for a in (110,110):
        f=step(s,f,a);states.append(snap(e,f))
    files.write(HERE/'BASELINE.json',dict(signature=edition.interface_signature().state_sha256,
                source=files.sha(SOURCE),states=states))
    print([(x['hp'],x['phase'],x['page'],x['raw_head'],x['options']) for x in states],flush=True)
if __name__=='__main__':run()
