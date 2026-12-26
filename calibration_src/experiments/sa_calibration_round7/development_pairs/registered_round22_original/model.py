"""Record the actual public inputs, private monster identities and card-selection bindings at discrepancies."""
from pathlib import Path
import gzip
import json

from ..registered_round20_effects import model as prior
from ..registered_slime_and_purge_effects import run as reference
from ..following_combat.capture import step
from ... import campaign as files
from .original import HERE

def snapshot(engine, frame):
    raw=engine._raw
    vector=frame.state.vector
    w=prior.horn.family.r3.ordinary.observer().inspect(engine._source._env)
    return dict(page=frame.page, floor=int(vector[3]),engine_steps=frame.engine_steps,
        ui=list(vector[3:10]), hp=int(vector[0]),block=int(vector[900]),turn=int(vector[902]),
        actions=[i for i,v in enumerate(frame.supported_actions) if v], gaps=list(frame.action_gaps),
        actors=[list(row) for row in prior.horn.family.r3.ordinary.rows(vector) if row[0]],
        private=w,selection=dict(raw.choice_metadata.get('selection',{})),bindings=[dict(action=int(t.policy_id),
        engine=int(t.simulator_id),operation=t.operation) for t in raw.bindings],
        cards=prior.horn.cards(prior.horn.backend(engine._source._env)),
        rng=prior.horn.moves(prior.horn.backend(engine._source._env)))

def run():
    route=reference.HERE/'originals/22.json.gz'
    report=json.loads(gzip.decompress(route.read_bytes()))
    ed=reference.edition;e=ed.make_engine();session=ed.make_session(e);f=session.reset(report['seed'])
    records={}
    for r in report['rows']:
        i=r['index'];a=r['public_action']
        if i in (163,164,165,166,167,233,234,235,239,240,241,242,255):
            before=snapshot(e,f)
        if a is not None:
            f=step(session,f,a)
        if i in (163,164,165,166,167,233,234,235,239,240,241,242,255):
            records[i]=dict(action=a,before=before,after=snapshot(e,f))
    files.write(HERE/'MODEL_22.json',dict(signature=ed.interface_signature().state_sha256,replay=files.sha(route),observations=records))
    print(len(records),f.done,flush=True)
if __name__=='__main__':run()
