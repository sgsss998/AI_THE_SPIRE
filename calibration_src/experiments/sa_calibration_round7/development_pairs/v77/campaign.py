"""Track the original process for the playthrough that was actually audited, including search policies."""
from importlib import import_module
from types import SimpleNamespace
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...ordinary_pairs.reward_inventory.map_return.integration import batch,runner,geometry,compare
from ...late_shops.courier.training import campaign as original
from ... import campaign as files
from ...episode import fingerprint

def checked_plays(seed,style,cap,module,checks,engine_config,policy):
    sessions=[]
    active=None
    class Tracked:
        def __init__(self,owner):
            self.owner=owner
        def __getattr__(self,name):
            return getattr(self.owner,name)
        def record(self,frame):
            nonlocal active
            active=(self,frame)
            return frame
        def reset(self,*args,**kw):return self.record(self.owner.reset(*args,**kw))
        def step(self,*args,**kw):return self.record(self.owner.step(*args,**kw))
    def make_session(engine):
        s=Tracked(module.make_session(engine));sessions.append(s);return s
    audit_owner=None
    def audit(frame):
        nonlocal audit_owner
        if active is None or active[1] is not frame:raise ValueError('Audited state is not the observed session output')
        if audit_owner is not None and audit_owner is not active[0]:raise ValueError('Two processes contributed to one audited episode')
        audit_owner=active[0]
        return checks.audit_frame(frame)
    instrumented=SimpleNamespace(audit_frame=audit,audit_transition=checks.audit_transition)
    bridge=SimpleNamespace(__name__=module.__name__,__file__=module.__file__,interface_signature=module.interface_signature,
                           make_engine=lambda:module.make_engine(**engine_config),make_session=make_session)
    with geometry.for_runtime(module),geometry.using(module.interface_signature()):
        row,trace=runner.instrument(policy)(seed,style,cap,bridge,instrumented)
    if audit_owner is None or active[0] is not audit_owner or fingerprint(active[1])!=trace[-1]:
        raise ValueError('Final process does not match the retained full state trace')
    row['process_rng']=audit_owner.process_record()
    row['created_sessions']=len(sessions)
    return row,trace

trial=bind(original.trial,checked_plays=checked_plays)
transcript=bind(original.transcript,trial=trial)
def worker(job,edition,cap):
    with geometry.for_runtime(import_module(edition)):
        native=bind(original.witnessed.native_actions,compare=compare)
        return bind(original.worker,geometry=geometry,trial=trial,transcript=transcript,native_actions=native)(job,edition,cap)

def environment(name):
    report=batch.environment(name)
    path=Path(__file__).resolve()
    report['runner_sources'][str(path.relative_to(files.HERE.resolve()))]=files.sha(path)
    return report

def run():
    # Inject the audited worker into the same immutable development registration.
    entry=bind(batch.main,environment=environment,runner=SimpleNamespace(worker=worker))
    entry()
if __name__=='__main__':run()
