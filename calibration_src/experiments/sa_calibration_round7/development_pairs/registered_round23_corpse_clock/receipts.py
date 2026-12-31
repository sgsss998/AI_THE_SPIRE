"""Record and check the second wait without treating it as another card landing."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_hand_bottle_rules.bark import receipts as landing
from . import timers
OP='wait_struck_creature_death_timer'
def allowed(monster,slot,status):
    return (monster,slot,status) in ((timers.LOUSE[1],1,timers.POISON),(timers.GREMLINS[2],2,timers.WEAK))
def with_parent(previous):
    def note(b,a,n,i,geometry):
        clock=getattr(b,'strike_clock',None)
        if a==223 and clock is not None and clock.phase=='flight':
            return landing.note(b,a,n,i,geometry)
        if a!=223 or clock is None or clock.phase not in ('landed','after_card'):return previous.note(b,a,n,i,geometry)
        x,y=b.state.vector,n.state.vector;j=clock.at()
        if not (n.strike_clock and n.strike_clock.phase in ('faded','faded_after_card') and x[:j]==y[:j] and x[j+1:]==y[j+1:] and
                x[j]==clock.stacks and y[j]==0 and b.engine_steps==n.engine_steps and b.frame_id!=n.frame_id and not n.supported_actions[223]):
            raise ValueError('Only one retired creature power may finish on its original timer')
        return dict(index=i,action=a,operation=OP,slot=clock.slot,monster=int(clock.head[0]),maximum=int(clock.head[2]),status=clock.field,
                    stacks=clock.stacks,source=landing.fingerprint(b).hex(),after=landing.fingerprint(n).hex())
    def verify_extra(row,shape,parent_verify):
        records=row.get('extended_actions') or []
        if not any(r.get('operation')==OP for r in records):return previous.verify_extra(row,shape,parent_verify)
        assert (shape.width,shape.actions)==(3657,224) and row['model_interface']==dict(version=shape.version,actions=224,observation=3657)
        assert [(r['index'],r['action']) for r in records]==[(i,a) for i,a in enumerate(row['actions']) if a>=193]
        for r in records:
            if r.get('operation')!=OP:
                previous.verify_extra(dict(model_interface=row['model_interface'],actions=[r['action']],extended_actions=[dict(r,index=0)]),shape,parent_verify)
                continue
            assert r['action']==223 and allowed(r['monster'],r['slot'],r['status'])
            assert type(r['maximum']) is int and r['maximum']>0 and type(r['stacks']) is int and r['stacks']>0
            assert landing.SHA.fullmatch(r['source']) and landing.SHA.fullmatch(r['after']) and r['source']!=r['after']
    return SimpleNamespace(note=note,verify_extra=verify_extra,build=bind(landing.build,note=note))
