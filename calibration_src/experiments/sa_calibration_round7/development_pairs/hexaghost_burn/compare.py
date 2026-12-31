"""Add independent physical end-turn evidence to the existing full-width original comparator."""
from contextvars import ContextVar
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..card_instances_fresh.prefix import journal
from ..retail_bowl_binding.controls import wrap as bowl
from .receipts import resolve
from ... import campaign

_measure=ContextVar('r7_burn_measured',default=None)

def positions(rows):
    keys={}
    for r in rows:
        before=r['before']['raw']['game_state']
        if (r['command']!='end' or not any(c['id']=='Burn' for c in (before.get('combat_state') or {}).get('hand',[]))):continue
        for phase in ('before','after'):
            snap=r[phase]
            keys.setdefault((snap['session'],snap['sequence']),[]).append((str(r['index']),phase))
    return keys

def observe(frame,engine):
    v=frame.state.vector
    ids=engine._source._backend.CARD_IDS
    return dict(hp=v[0],block=v[900],turn=int(v[902])+1,monster=list(v[993:1045]),
                model_hand=[[ids[int(v[i])-1],int(v[i+1])] for i in range(1253,1313,6) if v[i]])

def compose(parent):
    controls=bowl(parent.methods)
    def build(sig):
        ordinary=controls.make_comparator(sig)
        def check(e,f,snap):
            result=ordinary(e,f,snap)
            context=_measure.get()
            if context:
                keys,data=context
                for i,phase in keys.get((snap['session'],snap['sequence']),()):
                    data.setdefault(i,{})[phase]=observe(f,e)
            return result
        return check
    methods=SimpleNamespace(**dict(vars(controls),make_comparator=build))
    broader=bind(parent.broader,methods=methods)
    raw=bind(parent.raw,broader=broader)
    review=bind(parent.review,raw_comparator=SimpleNamespace(adjudicate=raw))
    previous=bind(parent.adjudicate,previous=SimpleNamespace(adjudicate=review))
    def adjudicate(folder,name,dev=False,**options):
        rows=journal(folder/'ACTIONS.jsonl')
        data={}
        handle=_measure.set((positions(rows),data))
        try:result=previous(folder,name,dev,**options)
        finally:_measure.reset(handle)
        findings=resolve(folder,result,data)
        remaining=findings['remaining']
        passed=result['naturally_replayed'] and result['checked_original_inputs']==result['original_inputs'] and not remaining
        if not findings['verified'] and bool(passed)!=result['passing_in_measured_scope']:
            raise ValueError('Unrelated comparator verdict changed')
        return dict(result,end_turn_findings_before_binding=result['unbound_or_different'],bound_end_turn_burns=findings['verified'],
                    unbound_or_different=remaining,first_problem=next(iter(remaining),None),passing_in_measured_scope=passed)
    return SimpleNamespace(methods=methods,adjudicate=adjudicate)

if __name__=='__main__':
    from . import probe
    from ..combined_combat import native_compare as parent
    from ..combined_combat_belts import edition
    result=compose(parent).adjudicate(probe.SOURCE,edition.__name__,True)
    campaign.write(probe.HERE/'WITH_BOWL.json',dict(edition=edition.__name__,signature=result['signature']['state_sha256'],
        inputs=result['checked_original_inputs'],journal=result['journal_sha256'],verified=result['bound_end_turn_burns'],
        pending=result['unbound_or_different']))
    print(result['first_problem'])
